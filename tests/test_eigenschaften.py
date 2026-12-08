"""Eigenschaften der Kern-Einheiten (DEMO-PLAYBOOK §1b): Profilgenerator, Abfallmodelle (Mini-Instanzen von Hand), CTM mit Engpass, Abzweig, Handintegration.

Nullspaltenregel: jedes Abfallmodell schaltet (Abfall-Schritte über 0) und erhöht die Verzögerung; sonst liefe die Variante nie."""

import numpy as np
import pytest

import kfa_ctm as K
import kfa_engpass as E
import kfa_rng as R

QB = 5000.0
QC = 2500.0                                             # Kapazität je Spur


def _profile(n=8, basis=21261500, horizont=3.0):
    return [E.profil(R.SplitMix64(basis + k), QB, horizont_h=horizont) for k in range(n)]


# ------------------------------------------------------------------ Profilgenerator
def test_profil_ist_bei_gleichem_zufalls_seed_gleich_und_bei_anderem_verschieden():
    a, ma = E.profil(R.SplitMix64(5), QB)
    b, mb = E.profil(R.SplitMix64(5), QB)
    c, _ = E.profil(R.SplitMix64(6), QB)
    assert np.array_equal(a, b) and ma == mb
    assert not np.array_equal(a, c)


def test_profil_hat_die_vereinbarten_grenzen():
    for lam, meta in _profile(40, horizont=5.0):
        assert len(lam) == 5 * 360
        assert 0.25 <= meta["l0"] <= 0.70
        assert lam.max() <= 1.45 * QB + 1e-9 and lam.min() > 0
        assert len(meta["spitzen"]) in (1, 2)
        assert meta["eps"] == pytest.approx(lam.max() / QB - 1.0, abs=1e-12)
        for _, breite, hoehe in meta["spitzen"]:
            assert 0.12 <= breite <= 0.45 and 0.25 <= hoehe <= 0.95


def test_rechteckprofil_hat_zwei_werte_und_die_gewaehlte_spitzenlage():
    lam = E.rechteck(3000.0, 6500.0, 0.5, 0.5, 2.0)
    assert set(np.unique(lam)) == {3000.0, 6500.0}
    assert (lam == 6500.0).sum() == 180                   # 30 min zu 10 s
    assert lam[179] == 3000.0 and lam[180] == 6500.0 and lam[359] == 6500.0 and lam[360] == 3000.0


def test_horizont_reicht_bis_zum_abbau():
    """Der Horizont nach `horizont_rechteck` enthält den Abbau mit Abfall plus Rest, in allen Reglerstellungen der Seitenleiste."""
    for l in (0.3, 0.5, 0.7):
        for e in (0.05, 0.45):
            for T in (1 / 6, 2.0):
                for d in (0.0, 0.15):
                    h = E.horizont_rechteck(l, e, T, d)
                    stau = (1 + e - (1 - d)) * T
                    assert h >= 0.5 + T + stau / ((1 - d) - l) + 0.25 - 1e-12


# ------------------------------------------------------------------ Abfallmodelle (Mini-Instanzen)
def _schalte(modus, folge, dt_s=10.0):
    """Wendet `aktualisieren` auf eine Folge (Senden der Vorzelle, Dichte je Spur der Vorzelle) an; Rückgabe der Flags."""
    z = E.AbfallZustand(modus)
    return [z.aktualisieren(s, r, QB, 4500.0, 25.0, dt_s) for s, r in folge]


def test_schwelle_ist_zustandslos():
    f = _schalte("schwelle", [(4000.0, 20.0), (5200.0, 30.0), (4600.0, 30.0), (5000.0, 30.0), (5100.0, 30.0)])
    assert f == [False, True, False, False, True]                      # genau über Q_B, nicht bei Q_B


def test_hysterese_haelt_bis_unter_den_abgesenkten_wert():
    f = _schalte("hysterese", [(4000.0, 20.0), (5200.0, 30.0), (4800.0, 30.0), (4600.0, 30.0), (4500.0, 30.0), (4600.0, 30.0)])
    assert f == [False, True, True, True, False, False]


def test_zwei_kapazitaeten_gilt_solange_die_vorzelle_gestaut_ist():
    f = _schalte("zwei", [(4000.0, 20.0), (4000.0, 26.0), (4000.0, 30.0), (4000.0, 25.0), (4000.0, 40.0)])
    assert f == [False, True, True, False, True]                       # genau ρ_c zählt nicht als gestaut


def test_zeitbegrenzt_endet_nach_15_minuten_und_beginnt_erst_nach_der_aufloesung_neu():
    folge = [(0.0, 30.0)] * 100 + [(0.0, 20.0)] + [(0.0, 30.0)] * 3
    f = _schalte("zeitbegrenzt", folge)
    assert f[:90] == [True] * 90 and f[90:100] == [False] * 10         # 90 Schritte zu 10 s = 900 s
    assert f[100] is False and f[101:] == [True] * 3                   # nach der Auflösung wieder 15 Minuten


def test_unbekanntes_abfallmodell_wird_abgelehnt():
    with pytest.raises(ValueError):
        E.AbfallZustand("gibt es nicht")


# ------------------------------------------------------------------ CTM mit Engpass
def test_nachfrage_unter_q_b_gibt_null_verzoegerung_und_wirkungslosen_abfall():
    for lam, _ in _profile(6):
        lam_unten = lam * (0.99 * QB / lam.max())
        for d in (0.0, 0.15):
            r = E.lauf_engpass(lam_unten, d)
            assert abs(r.verzoegerung) < 1e-6 and r.abfall_schritte == 0
            assert E.hand_lauf(lam_unten, QB, d).flaeche == 0.0


def test_verzoegerung_waechst_mit_dem_abfall():
    for lam, meta in _profile(10):
        if meta["eps"] <= 0.03:
            continue
        werte = [E.lauf_engpass(lam, d).verzoegerung for d in (0.0, 0.05, 0.10, 0.15)]
        assert werte == sorted(werte), werte


def test_nullspaltenregel_jedes_modell_schaltet_und_erhoeht_die_verzoegerung():
    lam = E.rechteck(3000.0, 6500.0, 0.5, 1.0, 4.0)
    basis = E.lauf_engpass(lam, 0.0)
    werte = {}
    for modus in E.MODELLE:
        r = E.lauf_engpass(lam, 0.10, modus)
        assert r.abfall_schritte > 0, modus
        assert r.verzoegerung > basis.verzoegerung * 1.1, modus
        werte[modus] = r
    assert werte["zeitbegrenzt"].verzoegerung < werte["zwei"].verzoegerung < werte["schwelle"].verzoegerung * 1.0001
    assert werte["zeitbegrenzt"].abfall_schritte <= 90 + 1


def test_ohne_abfall_gibt_es_keine_abfall_schritte():
    assert E.lauf_engpass(E.rechteck(3000.0, 6500.0, 0.5, 0.5, 2.0), 0.0).abfall_schritte == 0


def test_bilanz_und_dichtegrenzen_auf_vielen_profilen():
    for lam, _ in _profile(8):
        for d, modus in ((0.0, "schwelle"), (0.10, "schwelle"), (0.15, "zwei"), (0.10, "zeitbegrenzt")):
            r = E.lauf_engpass(lam, d, modus)
            assert abs(r.bilanz) < 1e-6
            assert r.dichte_min >= -1e-9
            assert r.dichte_max_spur <= 150.0 + 1e-9


def test_abzweig_teilt_die_verzoegerung_ohne_rest():
    for lam, _ in _profile(6):
        for D in (2, 5, 10):
            r = E.lauf_engpass(lam, 0.10, abzweig=66 - D, beta=0.2)
            assert r.d_abfahrer + r.d_engpass_nutzer == pytest.approx(r.verzoegerung, rel=1e-9, abs=1e-9)
            assert r.d_abfahrer >= -1e-9 and abs(r.bilanz) < 1e-6
            if r.ueberlauf_schritte == 0:
                assert r.d_abfahrer == pytest.approx(0.0, abs=1e-9)


def test_verzoegerung_der_engpass_nutzer_haengt_nicht_vom_stauraum_ab():
    """Konstruktion des FIFO-Abzweigs (kein Test einer Hypothese): die Engpass-Nutzer verlieren für jeden Stauraum dieselbe Verzögerung."""
    lam = E.rechteck(3000.0, 6500.0, 0.5, 1.0, 4.0)
    werte = [E.lauf_engpass(lam, 0.10, abzweig=66 - D, beta=0.2).d_engpass_nutzer for D in (2, 5, 10, 20, 40)]
    assert max(werte) - min(werte) < 1e-6 * max(werte)


def test_ohne_engpass_gibt_es_keine_verzoegerung_und_stueck1_gleiche_dichten():
    """Mit 3 Spuren überall (kein Engpass) liefert das CTM dieser Demo dieselben Dichten wie der Kern aus Stück 1 mit der Dichte je Spur."""
    fd = K.dreieck()
    lam = E.rechteck(2000.0, 6500.0, 0.2, 0.3, 1.0)
    schritte, k = len(lam), 36
    r = E.lauf_engpass(lam, 0.0, spuren_engpass=3, aufzeichnen=k)
    assert abs(r.verzoegerung) < 1e-8
    dx, dt = fd.vf * 10.0 / 3600.0, 10.0 / 3600.0
    rho = np.zeros(72)
    verlauf = []
    for i in range(schritte):
        rho, _ = K.schritt(fd, rho, dt / dx, zufluss=lam[i] / 3.0)
        if i % k == 0:
            verlauf.append(((i + 1) * dt, rho.copy()))
    assert len(verlauf) > 5
    for (t1, d1), (t2, d2) in zip(r.dichten[:len(verlauf)], verlauf):
        assert t1 == pytest.approx(t2, abs=1e-12) and np.allclose(d1, d2, atol=1e-10)


# ------------------------------------------------------------------ Handintegration
def test_handschleife_unter_der_kapazitaet_und_bei_gleichstand():
    lam = np.full(100, 5000.0)                                          # genau Q_B: keine Warteschlange (Zufluss > μ nötig)
    assert E.hand_lauf(lam, QB, 0.15).flaeche == 0.0
    lam2 = np.full(100, 5000.0 + 1e-6)
    assert E.hand_lauf(lam2, QB, 0.15).flaeche > 0.0


def test_handschleife_mit_aufzeichnung_gleicht_ohne_und_zaehlkurven_stimmen():
    lam = E.rechteck(3000.0, 6500.0, 0.5, 0.5, 2.0)
    a = E.hand_lauf(lam, QB, 0.10)
    b = E.hand_lauf(lam, QB, 0.10, aufzeichnen=True)
    assert a.flaeche == b.flaeche
    assert np.allclose(b.zufluss_kum - b.abfluss_kum, b.warteschlange, atol=1e-9)
    assert b.warteschlange.max() == pytest.approx(1000.0, abs=1e-9) and b.warteschlange[-1] == pytest.approx(0.0, abs=1e-9)
    assert np.all(np.diff(b.zufluss_kum) >= -1e-12) and np.all(np.diff(b.abfluss_kum) >= -1e-12)
