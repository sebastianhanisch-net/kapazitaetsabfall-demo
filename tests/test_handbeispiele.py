"""Handbeispiele (DEMO-PLAYBOOK §1b): jeder Wert ist von Hand gerechnet (Brüche mit `fractions`) und steht im Plan; die Einheiten werden dagegen geprüft.

Gruppen wie im Plan: A Handformeln (Warteschlangendiagramm, Rankine-Hugoniot, Vielfaches), C CTM gegen Hand, D Abfallmodelle und Messhorizont,
E Abzweig, F Greenshields, G IDM-Gleichgewicht (Gittersuche). Rechteckprofile liegen auf dem 10-s-Raster, die Handintegration ist dort exakt."""

import math
from fractions import Fraction as Fr

import numpy as np
import pytest

import kfa_engpass as E
import kfa_mikro as MI

QB = 5000.0
Q_QB = Fr(5000)


def _rect(grund, spitze, start_h, dauer_h, horizont_h):
    return E.rechteck(grund, spitze, start_h, dauer_h, horizont_h)


# ------------------------------------------------------------------ A: Handformeln mit Brüchen
def _hand_exakt(l0, q1, T, mu):
    """Fläche mit Brüchen: Q_max = (q1 - mu) T, T_ab = Q_max / (mu - l0), V = Q_max (T + T_ab) / 2."""
    q_max = (q1 - mu) * T
    t_ab = q_max / (mu - l0)
    return q_max, t_ab, q_max * (T + t_ab) / 2


def test_a1_ohne_abfall_warteschlange_750_flaeche_328_125():
    q_max, t_ab, v = _hand_exakt(Fr(3000), Fr(6500), Fr(1, 2), Q_QB)
    assert (q_max, v) == (750, Fr(328125, 1000))
    assert t_ab == Fr(750, 2000)                                           # 22,5 Minuten


def test_a2_mit_abfall_10_prozent_warteschlange_1000_flaeche_583_33():
    q_max, t_ab, v = _hand_exakt(Fr(3000), Fr(6500), Fr(1, 2), Fr(4500))
    assert (q_max, v) == (1000, Fr(1750, 3))
    assert t_ab == Fr(2, 3)                                                # 40 Minuten
    assert float(v) == pytest.approx(583.3333333, abs=1e-6)


def test_a3_vielfaches_16_neuntel():
    assert Fr(1750, 3) / Fr(328125, 1000) == Fr(16, 9)


def test_a4_rueckstaufront_rankine_hugoniot_ohne_und_mit_abfall():
    # ohne Abfall: rho_q = 3 * 150 - 5000 / 20 = 200 Fz/km, s = (5000 - 6500) / (200 - 65) = -100/9 km/h, Länge nach 30 min 50/9 km
    assert E.rueckstaudichte(5000.0) == pytest.approx(200.0, abs=1e-12)
    assert E.frontgeschwindigkeit(5000.0, 6500.0) == pytest.approx(-100.0 / 9.0, abs=1e-12)
    assert abs(E.frontgeschwindigkeit(5000.0, 6500.0)) * 0.5 == pytest.approx(50.0 / 9.0, abs=1e-12)
    # mit Abfall: rho_q = 450 - 225 = 225, s = -2000/160 = -12,5 km/h, Länge 6,25 km
    assert E.rueckstaudichte(4500.0) == pytest.approx(225.0, abs=1e-12)
    assert E.frontgeschwindigkeit(4500.0, 6500.0) == pytest.approx(-12.5, abs=1e-12)
    assert abs(E.frontgeschwindigkeit(4500.0, 6500.0)) * 0.5 == pytest.approx(6.25, abs=1e-12)


def test_a5_formeln_der_demo_geben_die_bruchwerte():
    assert E.warteschlange_nach_spitze(6500.0, 0.5, 4500.0) == pytest.approx(1000.0, abs=1e-9)
    assert E.abbauzeit(3000.0, 4500.0, 1000.0) == pytest.approx(2.0 / 3.0, abs=1e-12)
    assert E.flaeche_rechteck(3000.0, 6500.0, 0.5, 4500.0) == pytest.approx(1750.0 / 3.0, abs=1e-9)
    assert E.flaeche_rechteck(3000.0, 6500.0, 0.5, 5000.0) == pytest.approx(328.125, abs=1e-9)


def test_a6_handschleife_rechnet_dieselben_flaechen():
    lam = _rect(3000.0, 6500.0, 0.5, 0.5, 2.0)
    assert E.hand_lauf(lam, QB, 0.0).flaeche == pytest.approx(328.125, abs=1e-6)
    h = E.hand_lauf(lam, QB, 0.10)
    assert h.flaeche == pytest.approx(1750.0 / 3.0, abs=1e-6)
    assert h.warteschlange_max == pytest.approx(1000.0, abs=1e-9)


FAELLE_VIELFACHES = [(l, e, d) for l in (Fr(3, 10), Fr(1, 2), Fr(7, 10)) for e in (Fr(1, 20), Fr(1, 10), Fr(1, 5), Fr(2, 5)) for d in (Fr(1, 100), Fr(1, 20), Fr(1, 10), Fr(3, 20))]


@pytest.mark.parametrize("l, e, d", FAELLE_VIELFACHES)
def test_a7_vielfaches_formel_gegen_bruchrechnung_und_handschleife(l, e, d):
    """Formel (ε + δ)/ε · (1 − l)/(1 − l − δ) gegen die Brüche der Warteschlangenrechnung und gegen die Handschleife (24 und mehr Fälle, wie im Plan)."""
    T = Fr(1, 2)
    v0 = _hand_exakt(l * Q_QB, (1 + e) * Q_QB, T, Q_QB)[2]
    v1 = _hand_exakt(l * Q_QB, (1 + e) * Q_QB, T, (1 - d) * Q_QB)[2]
    formel = (e + d) / e * (1 - l) / (1 - l - d)
    assert v1 / v0 == formel
    assert E.vielfaches_formel(float(e), float(d), float(l)) == pytest.approx(float(formel), rel=1e-12)
    lam1 = E.rechteck_profil_qb(float(l), float(e), float(T), float(d), QB)
    h0, h1 = E.hand_lauf(lam1, QB, 0.0).flaeche, E.hand_lauf(lam1, QB, float(d)).flaeche
    assert h1 / h0 == pytest.approx(float(formel), rel=2e-3)             # 10-s-Raster: kleine Rasterabweichung der Spitzenränder
    assert h0 > 0


def test_a8_die_vielfaches_formel_haengt_nicht_von_der_dauer_ab():
    for T in (Fr(1, 6), Fr(1, 2), Fr(1), Fr(2)):
        v0 = _hand_exakt(Fr(3000), Fr(7000), T, Q_QB)[2]
        v1 = _hand_exakt(Fr(3000), Fr(7000), T, Fr(4500))[2]
        assert v1 / v0 == Fr(5, 3)


def test_a9_klein_ueberlast_vielfaches_4():
    # Preset „Kleine Überlast“: ε = 0,05, δ = 0,10, l = 0,6: (0,15 / 0,05) · (0,4 / 0,3) = 4
    assert E.vielfaches_formel(0.05, 0.10, 0.60) == pytest.approx(4.0, abs=1e-12)
    # „Große Überlast“: ε = 0,4: (0,5 / 0,4) · (4/3) = 5/3
    assert E.vielfaches_formel(0.40, 0.10, 0.60) == pytest.approx(5.0 / 3.0, abs=1e-12)
    # „Starker Abfall“: ε = 0,3, δ = 0,15: (0,45 / 0,3) · (0,4 / 0,25) = 2,4
    assert E.vielfaches_formel(0.30, 0.15, 0.60) == pytest.approx(2.4, abs=1e-12)


def test_a10_unter_der_kapazitaet_keine_warteschlange_und_kein_abfall_effekt():
    lam = _rect(3000.0, 4750.0, 0.5, 0.5, 2.0)
    for d in (0.0, 0.10, 0.15):
        h = E.hand_lauf(lam, QB, d)
        assert h.flaeche == 0.0 and h.warteschlange_max == 0.0


def test_a11_spitzenueberlast_und_q_engpass():
    assert E.q_engpass() == 5000.0
    assert E.spitzenueberlast(np.array([3000.0, 6500.0]), 5000.0) == pytest.approx(0.3, abs=1e-12)
    assert E.spitzenueberlast(np.array([3000.0, 4000.0]), 5000.0) < 0


# ------------------------------------------------------------------ C: CTM gegen Hand
@pytest.fixture(scope="module")
def lam_hand():
    return _rect(3000.0, 6500.0, 0.5, 0.5, 2.0)


def test_c1_ctm_gleich_handwert(lam_hand):
    r0, r1 = E.lauf_engpass(lam_hand, 0.0), E.lauf_engpass(lam_hand, 0.10)
    assert r0.verzoegerung == pytest.approx(328.125, rel=2e-3)
    assert r1.verzoegerung == pytest.approx(1750.0 / 3.0, rel=2e-3)
    assert r1.verzoegerung / r0.verzoegerung == pytest.approx(16.0 / 9.0, rel=3e-3)


def test_c2_fahrzeugerhaltung(lam_hand):
    for d in (0.0, 0.10):
        assert abs(E.lauf_engpass(lam_hand, d).bilanz) < 1e-6


def test_c3_rueckstau_am_ende_der_spitze(lam_hand):
    """Handwerte 5,56 und 6,25 km; die Zellen sind 0,278 km lang, also Abweichung unter 0,6 km."""
    r0 = E.lauf_engpass(lam_hand, 0.0, aufzeichnen=1)
    r1 = E.lauf_engpass(lam_hand, 0.10, aufzeichnen=1)
    dx = 100.0 * 10.0 / 3600.0
    assert abs(r0.rueckstau_max_zellen * dx - 5.556) < 0.6
    assert abs(r1.rueckstau_max_zellen * dx - 6.25) < 0.6


def test_c4_nachfrage_unter_der_kapazitaet_gibt_null():
    lam = _rect(3000.0, 4900.0, 0.5, 0.5, 2.0)
    for d in (0.0, 0.15):
        assert abs(E.lauf_engpass(lam, d).verzoegerung) < 1e-8
        assert E.hand_lauf(lam, QB, d).flaeche == 0.0


# ------------------------------------------------------------------ D: Abfallmodelle und Messhorizont
@pytest.fixture(scope="module")
def modelle_d():
    lam = _rect(3000.0, 5600.0, 0.5, 1.0, 3.0)
    d0 = E.lauf_engpass(lam, 0.0).verzoegerung
    return d0, {m: E.lauf_engpass(lam, 0.10, m).verzoegerung for m in E.MODELLE}


def test_d1_bis_d4_abfallmodelle_auf_demselben_profil(modelle_d):
    d0, dm = modelle_d
    assert d0 == pytest.approx(390.0, rel=2e-3)
    assert dm["schwelle"] == pytest.approx(953.3, rel=2e-3)
    assert dm["hysterese"] == pytest.approx(953.3, rel=2e-3)
    assert dm["zwei"] == pytest.approx(946.1, rel=3e-3)
    assert dm["zeitbegrenzt"] == pytest.approx(539.7, rel=5e-3)


def test_d5_vielfache_2_44_gegen_1_38(modelle_d):
    d0, dm = modelle_d
    assert dm["schwelle"] / d0 == pytest.approx(2.44, rel=3e-3)
    assert dm["zeitbegrenzt"] / d0 == pytest.approx(1.38, rel=5e-3)


@pytest.mark.parametrize("dauer_h, horizont_h, erwartet, rel", [(0.5, 2.0, 5.0 / 3.0, 2e-3), (1.0, 2.5, 1.556, 7e-3), (1.0, 6.0, 5.0 / 3.0, 2e-3)])
def test_d13_bis_d15_messhorizont(dauer_h, horizont_h, erwartet, rel):
    """ε = 0,4, δ = 0,10, Grundlast 0,6: die Formel 5/3 gilt, wenn die Grundlast bis zum Abbau anhält; endet die Nachfrage eine Stunde nach einer 60-min-Spitze, ist die
    Warteschlange noch nicht abgebaut (Abbau mit Abfall 1,87 h) und das gemessene Vielfache liegt darunter (Messung 1,556)."""
    lam = _rect(3000.0, 7000.0, 0.5, dauer_h, horizont_h)
    assert E.lauf_engpass(lam, 0.10).verzoegerung / E.lauf_engpass(lam, 0.0).verzoegerung == pytest.approx(erwartet, rel=rel)


def test_d6_d7_kurze_spitze_warteschlange_waechst_auf_500():
    lam_k = np.concatenate([_rect(3000.0, 5100.0, 0.5, 1 / 6, 0.6667)[:int(0.6667 * 360)], np.full(int(2.0 * 360), 4700.0)])
    h = E.hand_lauf(lam_k, QB, 0.10)
    assert (5100 - 4500) / 6 == pytest.approx(100.0, abs=1e-12) and 100.0 + (4700 - 4500) * 2.0 == pytest.approx(500.0, abs=1e-12)
    assert h.warteschlange_ende == pytest.approx(500.0, abs=1e-6)
    rs = E.lauf_engpass(lam_k, 0.10, "schwelle").verzoegerung
    rh = E.lauf_engpass(lam_k, 0.10, "hysterese").verzoegerung
    rz = E.lauf_engpass(lam_k, 0.10, "zwei").verzoegerung
    assert rs == pytest.approx(h.flaeche, rel=3e-3) and rh == pytest.approx(h.flaeche, rel=3e-3)
    assert 0.80 * h.flaeche < rz < 0.95 * h.flaeche


def test_d10_bis_d12_kleine_warteschlange_zwei_kapazitaeten_gibt_null():
    """30 s Spitze mit 5100 Fz/h, danach 2 h mit 4700 Fz/h: die Warteschlange von 5 Fz wächst (Abfluss 4500, solange sie besteht) auf 405 Fz."""
    lam = np.concatenate([np.full(180, 3000.0), np.full(3, 5100.0), np.full(720, 4700.0)])
    h = E.hand_lauf(lam, QB, 0.10)
    exakt = 0.5 * 5.0 * (30 / 3600) + (5.0 * 2.0 + 0.5 * 200.0 * 2.0 ** 2) + 0.5 * 405.0 * (405.0 / 4500.0)
    assert h.warteschlange_ende == pytest.approx(405.0, abs=1e-6) and h.flaeche == pytest.approx(exakt, rel=1e-6)
    assert exakt == pytest.approx(428.2, abs=0.05)
    assert E.lauf_engpass(lam, 0.10, "schwelle").verzoegerung == pytest.approx(h.flaeche, rel=3e-3)
    assert E.lauf_engpass(lam, 0.10, "hysterese").verzoegerung == pytest.approx(h.flaeche, rel=3e-3)
    assert E.lauf_engpass(lam, 0.10, "zwei").verzoegerung < 0.01 * h.flaeche
    assert E.lauf_engpass(lam, 0.10, "zeitbegrenzt").verzoegerung < 0.01 * h.flaeche


# ------------------------------------------------------------------ E: Abzweig (FIFO)
def test_e1_abzweig_gesamtfluss_5625():
    beta = Fr(1, 5)
    f = min(Fr(7500), Fr(4500) / (1 - beta))
    assert f == 5625 and (1 - beta) * f == 4500 and beta * f == 1125


def test_e2_e3_hand_fuer_die_engpass_nutzer():
    lam = _rect(3000.0, 6500.0, 0.5, 0.5, 2.0)
    assert E.hand_lauf(0.8 * lam, QB, 0.10).flaeche == pytest.approx(350.0 / 3.0, rel=1e-6)
    assert 0.5 * 0.25 * 700 * 2800 / 2100 == pytest.approx(350.0 / 3.0, rel=1e-12)


@pytest.mark.parametrize("D, ueberlauf", [(10, False), (2, True)])
def test_e4_bis_e6_rueckstau_ueber_den_abzweig(D, ueberlauf):
    lam = _rect(3000.0, 6500.0, 0.5, 0.5, 2.0)
    r = E.lauf_engpass(lam, 0.10, abzweig=66 - D, beta=0.2)
    assert abs(r.bilanz) < 1e-6
    assert (r.ueberlauf_schritte > 0) == ueberlauf
    if ueberlauf:
        assert r.verzoegerung > 350.0 / 3.0
    else:
        assert r.verzoegerung == pytest.approx(350.0 / 3.0, rel=2e-3)
        assert r.d_abfahrer == pytest.approx(0.0, abs=1e-9)
    assert r.d_abfahrer + r.d_engpass_nutzer == pytest.approx(r.verzoegerung, rel=1e-9)


def test_e8_e9_abfahrer_verlieren_14_89_und_die_falsche_formel_ueberschaetzt():
    lam = _rect(3000.0, 6500.0, 0.5, 0.5, 2.0)
    r = E.lauf_engpass(lam, 0.10, abzweig=64, beta=0.2)
    assert r.verzoegerung - 350.0 / 3.0 == pytest.approx(14.89, abs=0.15)
    assert E.hand_lauf(lam, QB, 0.10).flaeche > 4 * r.verzoegerung


# ------------------------------------------------------------------ F: Greenshields (freie Fahrt verlangsamt sich)
def test_f_greenshields_stationaerer_zustand_und_zusatzzeit():
    vf, rj, q_lane = 100.0, 150.0, 1500.0
    rho = (rj - math.sqrt(rj ** 2 - 4 * rj * q_lane / vf)) / 2.0
    v = vf * (1 - rho / rj)
    assert rho * v == pytest.approx(q_lane, rel=1e-12)
    extra = 20.0 * (1.0 / v - 1.0 / vf)                            # Stunden je Fahrzeug auf 20 km, ohne jeden Engpass (Dreieck: 0)
    assert 0.02 < extra < 0.04


# ------------------------------------------------------------------ G: IDM-Gleichgewicht (Gittersuche, unabhängig vom Code der Demo)
def _kapazitaet(T, s0, l=5.0, v0=120.0 / 3.6):
    v = np.linspace(0.01, v0 * 0.9999, 200001)
    q = v / ((s0 + v * T) / np.sqrt(1 - (v / v0) ** 4) + l)
    k = int(np.argmax(q))
    return float(q[k]) * 3600.0


def test_g1_g2_kapazitaet_der_beiden_parametersaetze_je_spur():
    c15, c16 = _kapazitaet(1.5, 2.0), _kapazitaet(1.6, 2.0)
    assert 1830 < c15 < 1840 and 1738 < c16 < 1748
    for name, T in (("vergleich", 1.5), ("original", 1.6)):
        tab = MI.idm_tabelle(T, MI.V0, MI.SAETZE[name])
        assert tab.q_max == pytest.approx(_kapazitaet(T, 2.0), rel=1e-3)


def test_g3_g5_gleichgewicht_beschleunigung_null():
    P = MI.SAETZE["original"]
    for v in (5.0, 15.0, 20.0, 30.0):
        s = float(MI.s_gleichgewicht(v, 1.6, MI.V0, P))
        assert MI.beschleunigung_skalar(v, v, s, 1.6, MI.V0, P) == pytest.approx(0.0, abs=1e-12)
        a, _ = MI.beschleunigung(np.array([s + 5.0, 0.0]), np.array([v, v]), 1.6, MI.V0, P)
        assert a[1] == pytest.approx(0.0, abs=1e-12)
    assert 1000.0 / (2.0 + 5.0) == pytest.approx(142.857142857, abs=1e-6)
