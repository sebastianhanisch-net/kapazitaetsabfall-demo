"""Orakel-Test kapazitaetsabfall-demo: Verzögerung, Vielfaches und Rückstaufront gegen andere Rechenwege (ORACLE-PLAYBOOK §2, „zweites Verfahren / geschlossene Formel“).

1. Verzögerung gegen die Definition: Zählkurven A(t) (Zufluss) und D(t) (Abfluss) in **1-s-Schritten**, Verzögerung = Fläche zwischen den Kurven = Summe Warteschlange mal Zeit.
   Das ist ein anderer Weg als die Handschleife der Demo (Schritte zu 10 s, Auflösung als Dreieck) und die Schnelle Formel V = ½ T² (q₁ − μ)(q₁ − q₀)/(μ − q₀) (Brüche).
2. Vielfaches des Abfalls: die Formel (ε + δ)/ε · (1 − l)/(1 − l − δ) gegen das Verhältnis der Zählkurven-Flächen.
3. Rückstaufront: die Rankine-Hugoniot-Geschwindigkeit der Demo gegen (a) die Fahrzeugerhaltung (Fahrzeuge in der Warteschlange / Dichtesprung) und (b) die Lage der Front in den
   Dichten des CTM (gemessen als Kette gestauter Zellen), mit zwei Zellen Toleranz.
4. Das CTM mit Engpass gegen eine zweite Umsetzung mit Schleifen über Zellen (Skalare statt Vektoren, Flussfunktion einzeln hingeschrieben). Sie prüft die Vektorisierung, die
   Abfallmodelle und den Abzweig, nicht das Modell selbst (das prüfen 1 bis 3).
5. Spearman-Rangkorrelation gegen scipy (nur wenn scipy im Test-venv liegt).
Das Orakel wurde an den Handbeispielen geprüft (test_orakel_handbeispiel)."""

import math

import numpy as np
import pytest

import kfa_engpass as E
import kfa_mikro as MI
import kfa_rng as R

QB = 5000.0
VF, W, RJ = 100.0, 20.0, 150.0
RC = W * RJ / (VF + W)


# ------------------------------------------------------------------ 1. Zählkurven in 1-s-Schritten
def zaehlkurven_flaeche(lam_10s, delta, qb=QB, dt_ein=10.0):
    """Verzögerung (Fz·h) aus Zählkurven in 1-s-Schritten. Abfluss: (1 − δ) Q_B, solange eine Warteschlange besteht oder der Zufluss über Q_B liegt, sonst min(Zufluss, Q_B)."""
    je = int(dt_ein)
    zufluss = np.repeat(np.asarray(lam_10s, dtype=float), je) / 3600.0       # Fz je Sekunde
    nachlauf = np.zeros(int(8 * 3600))                                        # nach dem Ende kommt nichts mehr
    zufluss = np.concatenate([zufluss, nachlauf])
    mu_s, qb_s = (1.0 - delta) * qb / 3600.0, qb / 3600.0
    A = D = 0.0
    flaeche_s = 0.0
    q_max = 0.0
    for z in zufluss:
        q = A - D
        raus = mu_s if (q > 1e-12 or z > qb_s) else min(z, qb_s)
        A_neu = A + z
        D_neu = min(A_neu, D + raus)
        # Fläche des Schritts: Trapez der Warteschlange (A − D) vor und nach dem Schritt
        flaeche_s += 0.5 * ((A - D) + (A_neu - D_neu))
        A, D = A_neu, D_neu
        q_max = max(q_max, A - D)
        if A - D < 1e-12 and A > 0 and z == 0.0:
            break
    return flaeche_s / 3600.0, q_max


def test_orakel_handbeispiel():
    """Das Orakel selbst an den Handwerten: 328,125 und 1750/3 Fz·h, größte Warteschlange 750 und 1000 Fz."""
    lam = E.rechteck(3000.0, 6500.0, 0.5, 0.5, 2.0)
    v0, q0 = zaehlkurven_flaeche(lam, 0.0)
    v1, q1 = zaehlkurven_flaeche(lam, 0.10)
    assert v0 == pytest.approx(328.125, abs=0.2) and q0 == pytest.approx(750.0, abs=1.0)
    assert v1 == pytest.approx(1750.0 / 3.0, abs=0.2) and q1 == pytest.approx(1000.0, abs=1.0)


@pytest.mark.parametrize("seed", range(6))
def test_haendische_flaeche_gleicht_zaehlkurven_auf_gauss_profilen(seed):
    lam, meta = E.profil(R.SplitMix64(21261300 + seed), QB, horizont_h=3.0)
    for delta in (0.0, 0.05, 0.15):
        erwartet, q_max = zaehlkurven_flaeche(lam, delta)
        h = E.hand_lauf(lam, QB, delta)
        assert h.flaeche == pytest.approx(erwartet, rel=2e-3, abs=0.05), (seed, delta)
        assert h.warteschlange_max == pytest.approx(q_max, rel=2e-3, abs=0.5), (seed, delta)


@pytest.mark.parametrize("l, e, T_min, d", [(0.3, 0.05, 20, 0.05), (0.5, 0.2, 30, 0.10), (0.7, 0.4, 20, 0.15), (0.6, 0.3, 30, 0.10), (0.4, 0.1, 40, 0.02)])
def test_vielfaches_formel_gegen_zaehlkurven(l, e, T_min, d):
    T = T_min / 60.0
    lam = E.rechteck_profil_qb(l, e, T, d, QB)
    v0, _ = zaehlkurven_flaeche(lam, 0.0)
    v1, _ = zaehlkurven_flaeche(lam, d)
    assert v1 / v0 == pytest.approx(E.vielfaches_formel(e, d, l), rel=2e-3)


# ------------------------------------------------------------------ 3. Rückstaufront
def test_front_aus_fahrzeugerhaltung():
    """Fahrzeugerhaltung: die Fahrzeuge der Warteschlange füllen die Länge L mit dem Dichtesprung ρ_q − q₁/v_f; L / T ist die Geschwindigkeit der Front."""
    for mu, q1 in ((5000.0, 6500.0), (4500.0, 6500.0), (4250.0, 7000.0), (4750.0, 5250.0)):
        T = 0.5
        fahrzeuge = (q1 - mu) * T
        rho_q = 3.0 * RJ - mu / W
        laenge = fahrzeuge / (rho_q - q1 / VF)
        assert E.frontgeschwindigkeit(mu, q1) == pytest.approx(-laenge / T, rel=1e-12)


def _front_zellen(dichte_je_spur, b0=66):
    """Länge der Kette gestauter Zellen (Dichte je Spur über ρ_c) unmittelbar vor der Engpasszelle."""
    n = 0
    for i in range(b0 - 1, -1, -1):
        if dichte_je_spur[i] > RC * 1.00001:
            n += 1
        else:
            break
    return n


@pytest.mark.parametrize("delta", [0.0, 0.10])
def test_front_im_ctm_gleicht_rankine_hugoniot(delta):
    """Spitze 6500 Fz/h ab Minute 30 (am Engpass kommt sie nach 18,3 km / 100 km/h an): die Front läuft mit der Geschwindigkeit der Demo; zwei Zellen Toleranz."""
    lam = E.rechteck(3000.0, 6500.0, 0.5, 0.5, 2.0)
    r = E.lauf_engpass(lam, delta, aufzeichnen=6)
    mu = (1.0 - delta) * QB
    s = abs(E.frontgeschwindigkeit(mu, 6500.0))
    dx = VF * 10.0 / 3600.0
    ankunft = 0.5 + 66 * dx / VF                                  # Spitze erreicht den Engpass
    geprueft = 0
    for zeit_h, dichte in r.dichten:
        if ankunft + 0.08 < zeit_h < 1.0 + 66 * dx / VF - 0.02:  # während die Spitze läuft; Spitzenende an der Front noch nicht angekommen
            erwartet = s * (zeit_h - ankunft) / dx
            assert abs(_front_zellen(dichte) - erwartet) <= 2.0, (zeit_h, _front_zellen(dichte), erwartet)
            geprueft += 1
    assert geprueft >= 10


# ------------------------------------------------------------------ 4. zweite Umsetzung des CTM (Schleifen)
def _f(r):
    return min(VF * r, W * (RJ - r))


def ctm_schleifen(lam, delta, modus="schwelle", abzweig=None, beta=0.0, n_zellen=72, b0=66, dt_s=10.0, zeit_s=900.0):
    """Zweite Umsetzung: je Zelle Skalare, Senden/Empfangen einzeln hingeschrieben. Gibt (Verzögerung, Fahrzeugzahl-Bilanz) zurück."""
    dt = dt_s / 3600.0
    dx = VF * dt
    spuren = [2.0 if i == b0 else 3.0 for i in range(n_zellen)]
    qb = 2.0 * _f(RC)
    kap = (1.0 - delta) * qb
    rho = [0.0] * n_zellen
    zugang = 0.0
    an = False
    bereit = True
    schritte_an = 0
    summe = n_ein = n_ab = n_aus = 0.0
    k = 0
    while True:
        z = lam[k] if k < len(lam) else 0.0
        if k >= len(lam) and sum(rho) * dx + zugang < 1e-6:
            break
        senden = [spuren[i] * _f(min(rho[i] / spuren[i], RC)) for i in range(n_zellen)]
        empfangen = [spuren[i] * _f(max(rho[i] / spuren[i], RC)) for i in range(n_zellen)]
        vor = b0 - 1
        if delta > 0.0:
            if modus == "schwelle":
                an = senden[vor] > qb * (1 + 1e-9)
            else:
                gestaut = rho[vor] / spuren[vor] > RC * (1 + 1e-9)
                if not gestaut:
                    an, bereit, schritte_an = False, True, 0
                elif modus == "zwei":
                    an = True
                elif bereit:
                    schritte_an += 1
                    an = schritte_an * dt_s <= zeit_s
                    bereit = an
                else:
                    an = False
        if an:
            senden[b0] = min(senden[b0], kap)
            empfangen[b0] = min(empfangen[b0], kap)
        fluss = [0.0] * (n_zellen + 1)
        fluss[0] = min(zugang / dt + z, empfangen[0])
        for i in range(1, n_zellen):
            fluss[i] = min(senden[i - 1], empfangen[i])
        fluss[n_zellen] = senden[n_zellen - 1]
        zu = list(fluss[:-1])
        ab = 0.0
        if abzweig is not None and beta > 0.0:
            fj = min(senden[abzweig - 1], empfangen[abzweig] / (1.0 - beta))
            fluss[abzweig] = fj
            zu[abzweig] = (1.0 - beta) * fj
            ab = beta * fj
        for i in range(n_zellen):
            rho[i] += dt / dx * (zu[i] - fluss[i + 1])
        zugang = max(0.0, zugang + dt * (z - fluss[0]))
        n_ein += dt * z
        n_ab += dt * ab
        n_aus += dt * fluss[n_zellen]
        summe += dt * (sum(rho) * dx + zugang)
        k += 1
    if abzweig is not None and beta > 0.0:
        frei = n_ein * abzweig * dt + (n_ein - n_ab) * (n_zellen - abzweig) * dt
    else:
        frei = n_ein * n_zellen * dt
    return summe - frei, n_ein - n_ab - n_aus - (sum(rho) * dx + zugang)


@pytest.mark.parametrize("modus", E.MODELLE[:1] + ("zwei", "zeitbegrenzt"))
@pytest.mark.parametrize("seed", range(3))
def test_ctm_gleicht_der_umsetzung_mit_schleifen(seed, modus):
    lam, _ = E.profil(R.SplitMix64(21261400 + seed), QB, horizont_h=2.5)
    for delta in (0.0, 0.10):
        erwartet, bilanz = ctm_schleifen(lam, delta, modus)
        r = E.lauf_engpass(lam, delta, modus)
        assert r.verzoegerung == pytest.approx(erwartet, rel=1e-9, abs=1e-7), (seed, modus, delta)
        assert abs(bilanz) < 1e-6


@pytest.mark.parametrize("D", [2, 10])
def test_abzweig_gleicht_der_umsetzung_mit_schleifen(D):
    lam = E.rechteck(3000.0, 6500.0, 0.5, 0.5, 2.0)
    erwartet, _ = ctm_schleifen(lam, 0.10, abzweig=66 - D, beta=0.2)
    r = E.lauf_engpass(lam, 0.10, abzweig=66 - D, beta=0.2)
    assert r.verzoegerung == pytest.approx(erwartet, rel=1e-9)


# ------------------------------------------------------------------ 5. Rangkorrelation
def test_rangkorrelation_gegen_scipy():
    stats = pytest.importorskip("scipy.stats")
    rng = np.random.default_rng(7)
    for n in (5, 12, 40):
        x = rng.normal(size=n)
        y = 0.6 * x + rng.normal(size=n)
        assert MI.rangkorrelation(x, y) == pytest.approx(float(stats.spearmanr(x, y)[0]), abs=1e-12)
    x, y = [1, 2, 2, 3, 3, 3, 4], [2, 1, 3, 3, 5, 4, 4]                          # Bindungen
    assert MI.rangkorrelation(x, y) == pytest.approx(float(stats.spearmanr(x, y)[0]), abs=1e-12)


def test_rangkorrelation_handwert():
    assert MI.rangkorrelation([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0, abs=1e-12)
    assert MI.rangkorrelation([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0, abs=1e-12)
    assert MI.rangkorrelation([1, 2, 3], [1, 3, 2]) == pytest.approx(0.5, abs=1e-12)
    assert not math.isnan(MI.rangkorrelation([1, 2, 3], [1, 2, 3]))
