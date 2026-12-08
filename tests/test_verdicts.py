"""Verdikte als reine Funktionen (DEMO-PLAYBOOK §1b): Texte an von Hand gesetzten Werten, jede Verzweigung, und in jeder Reglerstellung ohne nan im Text."""

import itertools
import re

import pytest

import kfa_constants as C
import kfa_evaluation as E
import kfa_messreihen as M


def _a(grundlast=60, eps=30, dauer=30, delta=10):
    return E.analyse(E.Settings(grundlast, eps, dauer, delta))


def test_handbeispiel_verdikt_an_den_handwerten():
    art, text = E.verdict_engpass(_a())
    assert art == "success"
    assert "CTM 583,33 Fz·h gegen Hand 583,33 Fz·h (+0,00 %)" in text and "Zellenlänge 0,28 km" in text
    assert "das 1,78-fache" in text                                           # 16/9, CTM, Hand und Formel
    assert text.count("1,78-fache") == 3


def test_ohne_abfall_kein_vielfaches_im_verdikt():
    art, text = E.verdict_engpass(_a(delta=0))
    assert art == "success" and "328,12 Fz·h" in text.replace("328,13", "328,12") and "Gegen ohne Abfall" not in text


@pytest.mark.parametrize("eps", [-10, -5, 0])
def test_nachfrage_nicht_ueber_q_b_gibt_info_ohne_warteschlange(eps):
    a = _a(eps=eps)
    art, text = E.verdict_engpass(a)
    assert art == "info" and "keine Warteschlange" in text and "Verzögerung ist 0" in text and "Der Abfall wirkt nicht" in text
    assert a.hand.flaeche == 0.0 and a.ctm.verzoegerung < 1e-6
    assert "4 750 Fz/h" in E.verdict_engpass(_a(eps=-5))[1] and "5 000 Fz/h" in text


def test_kennzahlen_der_analyse_an_den_handwerten():
    a = _a()
    assert a.warteschlange_ende_spitze == pytest.approx(1000.0) and a.front_spitze == pytest.approx(-12.5) and a.rueckstau_ende_spitze_km == pytest.approx(6.25)
    assert a.abbau_h * 60.0 == pytest.approx(40.0) and a.vielfaches_formel == pytest.approx(16.0 / 9.0)
    assert a.vielfaches_hand == pytest.approx(16.0 / 9.0, rel=1e-9) and a.vielfaches_ctm == pytest.approx(16.0 / 9.0, rel=3e-3)
    a0 = _a(delta=0)
    assert a0.warteschlange_ende_spitze == pytest.approx(750.0) and a0.front_spitze == pytest.approx(-100.0 / 9.0) and a0.abbau_h * 60.0 == pytest.approx(22.5)
    assert a0.vielfaches_ctm != a0.vielfaches_ctm                                    # nan: kein Vielfaches ohne Abfall


def test_verdikt_in_jeder_reglerstellung_ohne_nan_und_mit_gueltiger_art():
    for l, e, t, d in itertools.product((C.GRUNDLAST_MIN, C.GRUNDLAST_MAX), (C.EPS_MIN, 0, 5, C.EPS_MAX), (C.DAUER_MIN, C.DAUER_MAX), (C.DELTA_MIN, 1, C.DELTA_MAX)):
        art, text = E.verdict_engpass(_a(l, e, t, d))
        assert art in ("success", "info", "warning") and "nan" not in text.lower() and "inf" not in text.lower(), (l, e, t, d)


def test_vielfaches_verdikt_nennt_beide_saetze_und_die_streuung():
    z = E.vielfaches_gefroren(10, "alle")
    art, text = E.verdict_vielfaches(10, "alle überlasteten Profile", z)
    assert art == "info" and "Satz A" in text and "Satz B" in text and "Eine Schlagzeile braucht die Streuung" in text
    assert E.dez(z["a"]["median"], 2) in text and E.dez(z["b"]["median"], 2) in text and str(z["a"]["n"]) in text


def test_vielfaches_gefroren_bereiche_ordnen_sich_nach_der_ueberlast():
    """Je kleiner die Überlast, desto größer das Vielfache (beide Sätze, alle drei Abfälle)."""
    for n in ("a", "b"):
        for d in (0.05, 0.10, 0.15):
            klein, mittel, gross = (M.vielfaches_zeile(n, d, b)["median"] for b in ("klein", "mittel", "gross"))
            assert klein > mittel > gross > 1.0, (n, d)


def test_modellverdikt_an_den_zahlen_der_reihen():
    art, text = E.verdict_modelle(10)
    s, z, t = (M.modell_zeile(m, 0.10)["median"] for m in ("schwelle", "zwei", "zeitbegrenzt"))
    assert art == "info" and f"Schwelle Median das {E.dez(s, 2)}-fache" in text and f"Zwei Kapazitäten das {E.dez(z, 2)}-fache" in text and f"das {E.dez(t, 2)}-fache" in text
    assert t < z < s


def test_kleine_warteschlangen_beispiel():
    z = E.kleine_warteschlangen()
    art, text = E.verdict_kleine_warteschlangen(z)
    assert art == "warning" and z["warteschlange_ende"] == pytest.approx(405.0, abs=1e-6)
    assert z["hand"] == pytest.approx(428.2, abs=0.05) and z["schwelle"] == pytest.approx(z["hand"], rel=3e-3) and z["zwei"] < 0.01 * z["hand"] and z["zeitbegrenzt"] < 0.01 * z["hand"]
    assert "428,2 Fz·h" in text and "405 Fz" in text and "Zwei Kapazitäten 0,0 Fz·h" in text


def test_live_rechnung_ist_deterministisch_und_der_abfall_erhoeht():
    r1 = E.live_vielfaches(4242, "schwelle", 4)
    r2 = E.live_vielfaches(4242, "schwelle", 4)
    assert r1["zeilen"] == r2["zeilen"] and r1["profile"] == 4
    assert r1["ueberlastet"] >= 1
    meds = [r1["zeilen"][d]["median"] for d in C.DELTAS_TABELLE]
    assert meds == sorted(meds) and meds[0] >= 1.0
    art, text = E.verdict_live(r1, 4242, "schwelle")
    assert art == "info" and f"{r1['ueberlastet']} von 4 Profilen" in text and "Zufalls-Seed 4242" in text


def test_live_ohne_ueberlastete_profile_warnt():
    art, text = E.verdict_live({"profile": 12, "ueberlastet": 0, "zeilen": {}, "sekunden": 1.0}, 7, "zwei")
    assert art == "warning" and "keines überlastet" in text and "Zufalls-Seed 7" in text


@pytest.fixture(scope="module")
def rueckstau_standard():
    return E.analyse_rueckstau(E.Settings(), 20)


def test_rueckstau_verdikt_kurzer_stauraum_warnt_und_nennt_die_abfahrer(rueckstau_standard):
    art, text = E.verdict_rueckstau(rueckstau_standard, 2)
    assert art == "warning" and "nicht vom Stauraum ab" in text and "Der Rückstau erreicht die Abfahrt" in text and "Abfahrer verlieren" in text
    z = rueckstau_standard.zeilen[2]
    assert z.ueberlauf_schritte > 0 and f"{E.dez(z.d_abfahrer, 2)} Fz·h" in text


def test_rueckstau_verdikt_langer_stauraum_ist_erfolg(rueckstau_standard):
    art, text = E.verdict_rueckstau(rueckstau_standard, 40)
    assert art == "success" and "erreicht der Rückstau die Abfahrt nicht" in text and "die Abfahrer verlieren nichts" in text.replace("Die Abfahrer", "die Abfahrer")


def test_rueckstau_nutzer_verzoegerung_ist_fuer_alle_stauraeume_gleich_und_gleicht_der_hand(rueckstau_standard):
    a = rueckstau_standard
    for D, z in a.zeilen.items():
        assert z.d_engpass_nutzer == pytest.approx(a.hand_nutzer, rel=2e-3), D
        assert z.d_abfahrer + z.d_engpass_nutzer == pytest.approx(z.verzoegerung, rel=1e-9)


def test_rueckstau_handwerte_beim_standardprofil():
    """Standard (Grundlast 60 %, ε 30 %, 30 min, δ 10 %, β 20 %): Hand für die Engpass-Nutzer 116,67 Fz·h (Bruchrechnung 350/3)."""
    a = E.analyse_rueckstau(E.Settings(), 20)
    assert a.hand_nutzer == pytest.approx(350.0 / 3.0, rel=1e-6)
    r = E.rechenfehler_beispiel(a, 5)
    assert r["hand_gesamt"] == pytest.approx(1750.0 / 3.0, rel=1e-6) and r["faktor"] == pytest.approx(r["hand_gesamt"] / r["ctm_gesamt"])
    assert 4.5 < r["faktor"] < 5.5


def test_rueckstau_ohne_ueberlast_gibt_info():
    a = E.analyse_rueckstau(E.Settings(eps=-5), 20)
    art, text = E.verdict_rueckstau(a, 5)
    assert art == "info" and "keine Warteschlange" in text


def test_mikro_verdikt_nennt_die_gefrorenen_zahlen():
    art, text = E.verdict_mikro()
    assert art == "info" and "2,5 %" in text and "12,4 %" in text and "δ = 0,06" in text
    ab = M.mikro_abfall_abfluss("original", "zeitluecke")
    assert f"{ab['auswertbar']} von {ab['profile']}" in text


def test_kernfragen_haben_drei_paare_ohne_nan():
    kf = E.kernfragen()
    assert len(kf) == 3 and all(q.endswith("?") and a and "nan" not in a for q, a in kf)
    assert re.search(r"\d", kf[0][1]) and "Zufalls" not in kf[0][0]


def test_tabellen_der_app_haben_gleich_lange_spalten_und_keine_nan():
    for tab in (E.horizont_tabelle(), E.rueckstau_tabelle(), E.mikro_dataframe()):
        laengen = {len(v) for v in tab.values()}
        assert len(laengen) == 1 and laengen.pop() >= 4
        assert all("nan" not in str(x).lower() for v in tab.values() for x in v)
    f = E.formel_tabelle(60)
    assert [z["eps"] for z in f] == list(C.FORMEL_EPS) and all(len(z["werte"]) == len(C.DELTAS_TABELLE) for z in f)
    assert f[1]["werte"][1] == pytest.approx(8.0 / 3.0)                           # ε = 10 %, δ = 10 %: (0,2 / 0,1) · (0,4 / 0,3)
    assert f[0]["werte"][1] == pytest.approx(4.0) and f[3]["werte"][1] == pytest.approx(5.0 / 3.0)


def test_formatierer():
    assert E.dez(1.5, 2) == "1,50" and E.sig(0.00012345, 2) == "0,00012" and E.tsd(25600) == "25 600" and E.tsd(655.55) == "656"
    assert E.prozent(0.1234, 1) == "12,3 %" and E.vz(0.00123, 2) == "+0,12 %" and E.vz(-0.5, 0) == "-50 %"
