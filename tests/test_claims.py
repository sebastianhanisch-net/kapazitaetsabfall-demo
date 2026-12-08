"""Jede Zahl der README und der Kernantworten der App steht hier: Tabellen und Sätze werden aus data/kfa_*.json neu gebildet und in der README gesucht; die wichtigsten Zahlen
werden zusätzlich ohne die Auswertungsfunktionen der Demo direkt aus den JSON-Dateien nachgerechnet (Gegenprobe). Zahlen aus der Planung stehen nicht in der README.

Zahl in der README -> Test:
* Tabellen (Handrechnung, Abweichung, über 3 %, Konvergenz, Vielfaches, Formel, Modelle, Horizont, Rückstau, Mikro, Greenshields, kleine Warteschlangen): `test_tabelle_steht_in_der_readme[...]`
* Sätze mit Zahlen (A2, Ausreißer, Konvergenz, Streuung, Falle, Hysterese, zeitbegrenzt, zwei, Horizont, Rückstau, Rechenfehler, Vorhersage, Mikro, Greenshields): `test_satz_steht_in_der_readme[...]`
* Kernantworten der App: `test_kernantworten_*`; Verdikte der App: `tests/test_verdicts.py`
* Gegenproben aus den Rohdaten: `test_gegenprobe_*`; Konstanten (Q_B, Zellen, Seeds, Bootstrap): `test_konstanten_*`
* Alle übrigen Zahlen der README (Fließtext): `test_jede_zahl_im_fliesstext_ist_erlaubt` (Liste mit Begründung)"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "tools"))

import kfa_constants as C  # noqa: E402
import kfa_ctm as K  # noqa: E402
import kfa_engpass as EN  # noqa: E402
import kfa_evaluation as E  # noqa: E402
import kfa_make_tables as MT  # noqa: E402
import kfa_messreihen as M  # noqa: E402
import kfa_readme_tables as T  # noqa: E402

README = (WURZEL / "README.md").read_text(encoding="utf-8")
APP = (WURZEL / "app.py").read_text(encoding="utf-8")
ZEILEN = README.splitlines()


def daten(name):
    return json.loads((WURZEL / "data" / f"kfa_{name}.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ Tabellen und Sätze
@pytest.mark.parametrize("name", list(T.TABELLEN))
def test_tabelle_steht_in_der_readme(name):
    zeilen = T.TABELLEN[name]()
    assert len(zeilen) >= 4
    fehlend = [z for z in zeilen if z not in ZEILEN]
    assert not fehlend, fehlend


@pytest.mark.parametrize("name", list(T.saetze()))
def test_satz_steht_in_der_readme(name):
    assert T.saetze()[name] in README


def test_readme_ohne_platzhalter():
    for wort in ("TODO", "TESTZAHL", "ORAKEL-STUB", "Gerüst", "{{"):
        assert wort not in README, wort
    for wort in ("trägt", "tragen", "Saatwert", "Schwanz"):
        assert wort not in README, wort


def test_kernantworten_stehen_in_readme_und_app():
    kern = E.kernfragen()
    assert len(kern) == 3
    for frage, antwort in kern:
        assert frage in README and antwort in README
    assert "E.kernfragen()" in APP


def test_kernantworten_gegenprobe_aus_den_rohdaten():
    """Die Zahlen der drei Antworten aus den JSON-Dateien neu gezählt, ohne die Auswertungsfunktionen."""
    g = daten("handformel")["saetze"]
    antwort1, antwort2, antwort3 = (a for _, a in E.kernfragen())
    paare = {}
    for n in ("a", "b"):
        z = g[n]["delta"]
        paare[n] = [0, 0]
        for d in ("0", "0.05", "0.1", "0.15"):
            for c, h in zip(z[d]["ctm"], z[d]["hand"]):
                if h >= 1.0:
                    paare[n][0] += 1
                    paare[n][1] += abs(c - h) / h > 0.03
    assert f"In {paare['a'][1]} von {paare['a'][0]} Paaren (Satz B: {paare['b'][1]} von {paare['b'][0]})" in antwort1
    ctm0 = np.array(g["a"]["delta"]["0"]["ctm"])
    ctm5 = np.array(g["a"]["delta"]["0.05"]["ctm"])
    eps = np.array(g["a"]["eps"])
    ue = ctm0 >= 1.0
    quot = np.where(ue, ctm5 / np.where(ue, ctm0, 1.0), np.nan)
    mediane = (np.median(quot[ue]), np.median(quot[ue & (eps <= 0.10)]), np.median(quot[ue & (eps > 0.25)]))
    assert f"im Median das {mediane[0]:.2f}".replace(".", ",") in antwort2
    assert f"ε ≤ 0,10 das {mediane[1]:.1f}".replace(".", ",") in antwort2 and f"ε > 0,25 das {mediane[2]:.1f}".replace(".", ",") in antwort2
    r = daten("rueckstau")["profile"]["stauraum"]["5"]
    mit = sum(1 for s in r["ueberlauf_schritte"] if s > 0)
    assert f"in {mit} von {len(r['ueberlauf_schritte'])} Profilen" in antwort3
    assert f"{round(sum(r['abfahrer']))} Fz·h gegen {round(sum(r['nutzer']))} Fz·h" in antwort3


# ------------------------------------------------------------------ Gegenproben aus den Rohdaten
def test_gegenprobe_a2_zaehlung_ohne_auswertungsfunktion():
    g = daten("handformel")["saetze"]
    for n, (paare, ueber) in (("a", (695, 27)), ("b", (734, 20))):
        p = u = 0
        for d in ("0", "0.05", "0.1", "0.15"):
            for c, h in zip(g[n]["delta"][d]["ctm"], g[n]["delta"][d]["hand"]):
                if h >= 1.0:
                    p += 1
                    u += abs(c - h) / h > 0.03
        assert (p, u) == (paare, ueber)
        assert f"{ueber} von {paare}" in T.saetze()["a2"]
    assert max(M.paare_ueber(n)["betrag_max"] for n in ("a", "b")) == pytest.approx(0.1624, abs=5e-5)
    assert "16,2 %" in T.saetze()["a2"] and not M.paare_ueber("a")["erfuellt"] and not M.paare_ueber("b")["erfuellt"]
    assert not M.paare_ueber("a", 10.0)["erfuellt"] and not M.paare_ueber("b", 10.0)["erfuellt"]


def test_gegenprobe_median_der_abweichung_und_des_vielfachen():
    g = daten("handformel")["saetze"]["a"]
    c0, h0 = np.array(g["delta"]["0"]["ctm"]), np.array(g["delta"]["0"]["hand"])
    sel = h0 >= 1.0
    assert f"+{100 * np.median((c0[sel] - h0[sel]) / h0[sel]):.3f}".replace(".", ",") + " %" in T.abweichung()[2]
    c10 = np.array(g["delta"]["0.1"]["ctm"])
    v = c10[c0 >= 1.0] / c0[c0 >= 1.0]
    assert f"{np.median(v):.2f}".replace(".", ",") + " (" in T.vielfaches()[3]
    assert len(v) == 163 == int(M.zahl_ueberlastet("a")["ueberlastet"])


def test_gegenprobe_rueckstau_zaehlung_je_stauraum():
    r = daten("rueckstau")["profile"]["stauraum"]
    erwartet = {"40": 0, "20": 1, "10": 5, "5": 24, "2": 32}
    for D, n in erwartet.items():
        assert sum(1 for s in r[D]["ueberlauf_schritte"] if s > 0) == n
    nutzer = [sum(r[D]["nutzer"]) for D in r]
    assert max(nutzer) - min(nutzer) < 1e-6 * max(nutzer)
    assert f"{round(nutzer[0]):,}".replace(",", " ") in T.saetze()["rueckstau"]
    # die Vorhersage übertreibt, übersieht nie
    for D in ("40", "20", "10", "5", "2"):
        assert M.rueckstau_vorhersage(int(D))["nur_ctm"] == 0
    assert sum(M.rueckstau_vorhersage(D)["nur_vorhersage"] for D in M.STAURAEUME) > 0


def test_gegenprobe_modelle_hysterese_zwei_und_zeitbegrenzt():
    m = daten("modelle")["profile"]
    ohne = np.array(m["ohne"])
    ue = ohne >= 1.0
    assert int(ue.sum()) == 103
    med = {mod: np.median((np.array(m["modelle"][mod]["0.1"]["ctm"]) / ohne)[ue]) for mod in ("schwelle", "zwei", "zeitbegrenzt")}
    assert med["zeitbegrenzt"] < med["zwei"] < med["schwelle"]
    assert f"das {med['zeitbegrenzt']:.2f}".replace(".", ",") + "-fache" in T.saetze()["zeitbegrenzt"]
    sch, hys = np.array(m["modelle"]["schwelle"]["0.1"]["ctm"]), np.array(m["modelle"]["hysterese"]["0.1"]["ctm"])
    gleich = int((np.abs(hys[ue] / sch[ue] - 1) < 1e-3).sum())
    assert gleich == M.modell_gleiche_verzoegerung("hysterese", 0.10) == 102
    for mod in ("schwelle", "zwei", "zeitbegrenzt", "hysterese"):                  # Nullspaltenregel in den Reihen: jedes Modell schaltet in einigen Profilen
        assert M.modell_abfall_profile(mod, 0.10) > 0


def test_gegenprobe_mikro_abfluss_und_kalibrierung():
    z = daten("mikro")["zellen"]
    ab = {k: v["kal"]["delta_abfluss"] for k, v in z.items()}
    assert ab["vergleich|wunschgeschwindigkeit"] is None and ab["original|wunschgeschwindigkeit"] is None
    assert ab["original|zeitluecke"] / ab["vergleich|zeitluecke"] >= 2.0                        # Kriterium vorab
    assert f"{100 * ab['vergleich|zeitluecke']:.1f}".replace(".", ",") + " %" in T.saetze()["mikro"]
    assert f"{100 * ab['original|zeitluecke']:.1f}".replace(".", ",") + " %" in T.saetze()["mikro"]
    assert z["original|zeitluecke"]["kal"]["delta_verzoegerung"] == pytest.approx(0.06) and not z["original|zeitluecke"]["kal"]["am_rand"]
    for zeile in E.mikro_tabelle():
        assert 0.97 <= zeile["rang"] <= 1.0 + 1e-12, zeile                                      # „Rangkorrelation nahe 1 in allen Zeilen“
    kap = {k: v["kapazitaet_fd"] for k, v in z.items()}
    assert round(kap["vergleich|zeitluecke"]) == 1836 and round(kap["original|zeitluecke"]) == 1743


def test_gegenprobe_greenshields_und_horizont():
    g = daten("handformel")["greenshields"]
    assert g["qb"] == 7500.0 and K.greenshields().q_max == 3750.0 and K.greenshields().rho_c == 75.0
    z0, z1 = M.greenshields_zeile(0.0), M.greenshields_zeile(0.10)
    assert -0.12 < z0["netto_median"] < -0.10 and -0.12 < z1["netto_median"] < -0.10          # „etwa −11 %“ in der README
    assert z0["roh_median"] > 1.0 and 0.5 < z1["roh_median"] < 1.5
    h = M.rechteck_fall(0.40, 120)["delta"]["0.1"]
    assert h["lang"]["schwelle"] == pytest.approx(h["formel"], rel=2e-3) and h["kurz"]["schwelle"] < 0.9 * h["formel"]
    assert h["formel"] == pytest.approx(5.0 / 3.0, rel=1e-12)


def test_gegenprobe_konvergenz_median_fast_halbiert():
    k36, k72 = M.konvergenz_zeile(36), M.konvergenz_zeile(72)
    assert 1.8 < k36["median"] / k72["median"] < 2.1 and k72["max"] < k36["max"] and k36["n"] == k72["n"]


def test_gegenprobe_rueckstau_laenge_der_rechteckspitze():
    """Spalte „Längster Rückstau“ der Horizont-Tabelle: die Front nach Rankine-Hugoniot läuft mit rund 16 km/h gegen die Fahrtrichtung; in einer Stunde erreicht sie 18,3 km nicht, in zwei Stunden
    ja (die Spitze erreicht den Engpass erst nach 0,183 h, daher wird die Länge nach einer Stunde noch kürzer als |s| · 1 h). Die CTM-Zahlen müssen dazu passen."""
    qb = EN.q_engpass()
    s = abs(EN.frontgeschwindigkeit(0.9 * qb, 1.4 * qb))
    assert 16.0 < s < 16.2
    voll = EN.B0 * M.DX_KM                                                    # 66 Zellen vor dem Engpass = 18,33 km
    assert s * 1.0 < voll < s * 2.0
    z = {t: E.rueckstau_rechteck(t) for t in (15, 30, 60, 120)}
    assert z[120]["zellen"] == EN.B0 and z[120]["km"] == pytest.approx(voll) and z[120]["zugang_max"] > 1000.0
    assert z[15]["zellen"] < z[30]["zellen"] < z[60]["zellen"] < EN.B0 and all(z[t]["zugang_max"] == 0.0 for t in (15, 30, 60))
    assert z[60]["km"] < s * 1.0 + 1e-9                                       # nie länger als die Front in der Dauer der Spitze zurücklegt
    spalte = E.horizont_tabelle()[f"Längster Rückstau im CTM (Zellen vor dem Engpass, höchstens {EN.B0})"]
    assert spalte[-1].startswith(f"{EN.B0} (") and "alle 66" in T.saetze()["horizont"]


def test_gegenprobe_median_der_ueberlast_je_bereich():
    """Median von ε je Bereich ohne die Auswertungsfunktionen aus den Rohdaten; die Formel beim Median liegt unter dem gemessenen Median (der Median von ε erklärt den Abstand nicht)."""
    g = daten("handformel")["saetze"]
    for n in ("a", "b"):
        eps = np.array(g[n]["eps"])
        ue = np.array(g[n]["delta"]["0"]["ctm"]) >= 1.0
        for bereich, maske in (("klein", eps <= 0.10), ("mittel", (eps > 0.10) & (eps <= 0.25)), ("gross", eps > 0.25), ("alle", np.ones(len(eps), dtype=bool))):
            m = ue & maske
            assert M.eps_median(n, bereich)["n"] == int(m.sum()) and M.eps_median(n, bereich)["median"] == pytest.approx(float(np.median(eps[m])), rel=1e-12)
    for bereich in ("klein", "mittel", "gross"):
        formel = EN.vielfaches_formel(M.eps_median("a", bereich)["median"], 0.05, 0.6)
        assert formel < M.vielfaches_zeile("a", 0.05, bereich)["median"]
    assert "erklärt den Abstand zwischen der Formel-Tabelle und der Messung also nicht" in T.saetze()["eps_median"]


def test_kernantwort_eins_nennt_den_groessten_betrag_je_satz():
    antwort = E.kernfragen()[0][1]
    assert f"{E.prozent(M.paare_ueber('a')['betrag_max'])} in Satz A und {E.prozent(M.paare_ueber('b')['betrag_max'])} in Satz B" in antwort
    assert "höchstens 16,2 %" not in antwort                              # das Maximum gehört zu Satz B, nicht zum zuerst genannten Satz A
    assert "Abfall 5 % (Profilsatz A, CTM, Modell Schwelle)" in E.kernfragen()[1][1]


def test_auswertbar_und_rueckstau_spalte_stehen_im_code_wie_in_der_readme():
    """„auswertbar“ (Abfall aus dem Abfluss, Kalibrierprofile): mindestens 3 Zellen zu 0,2 km (0,6 km) und Zeitspanne mindestens 5 Minuten; die Spalte „Rückstau ≥ 0,6 km“ zählt die Bewertungsprofile."""
    import inspect

    import kfa_mikro as MI

    quelle = inspect.getsource(MI.beide_laeufe)
    assert 'm["qlen"] >= 3' in quelle and "(sel[-1] - sel[0]) >= 300.0" in quelle and "* 0.2" in quelle
    assert 'zelle=200.0, schwelle_kmh=50.0' in inspect.getsource(MI.mikro).replace("\n", " ") and "300.0" in inspect.getsource(MI.mikro)
    z = daten("mikro")["zellen"]["original|zeitluecke"]
    assert sum(a is not None for a in z["kal"]["abfall_abfluss"]) == M.mikro_abfall_abfluss("original", "zeitluecke")["auswertbar"]
    assert len(z["bewertung"]["mikro_rueckstau_km"]) == 20 and len(z["kal"]["abfall_abfluss"]) == 20
    assert "Kalibrierprofilen auswertbar" in T.saetze()["mikro"] and "Bewertungsprofilen" in README


def test_literaturabschnitt_hat_stufen_und_ohne_werkzeugwort():
    assert "## Literatur und Lesestufen" in README
    for wort in ("Werkzeugzusammenfassung", "Teile gelesen", "Fahrstreifenwechsel"):
        assert wort not in README and wort not in APP, wort


# ------------------------------------------------------------------ Konstanten und Methodik
def test_konstanten_der_readme():
    assert EN.q_engpass() == 5000.0 and EN.N_ZELLEN == 72 and EN.B0 == 66 and EN.DT_S == 10.0 and EN.HORIZONT_H == 5.0
    assert M.DX_KM == pytest.approx(0.2778, abs=5e-5) and 72 * M.DX_KM == pytest.approx(20.0, abs=1e-9)
    fd = K.dreieck()
    assert (fd.vf, fd.w, fd.rho_j, fd.rho_c, fd.q_max) == (100.0, 20.0, 150.0, 25.0, 2500.0)
    assert fd.vf * (EN.DT_S / 3600.0) / (M.DX_KM) == pytest.approx(1.0, abs=1e-12)                # CFL-Zahl 1
    assert EN.ZEITBEGRENZUNG_S == 900.0 and EN.SPUREN_VOR == 3 and EN.SPUREN_ENGPASS == 2
    assert C.DELTA_MAX == 15 and C.DELTA_MIN == 0 and C.START_H == 0.5
    assert M.GRENZE_ABWEICHUNG == 0.03 and M.DELTAS == (0.0, 0.05, 0.10, 0.15) and M.STAURAEUME == (40, 20, 10, 5, 2)


def test_konstanten_seeds_profilzahlen_und_bootstrap():
    assert min(MT.SEEDS.values()) == 21261211 and max(MT.SEEDS.values()) == 21261217 and "21261211 bis 21261217" in README
    assert MT.N_PROFILE == {"satz_a": 240, "satz_b": 240, "modelle": 150, "rueckstau": 120, "greenshields": 60}
    import inspect

    assert inspect.signature(M.boot_se_median).parameters["wiederholungen"].default == 400 and "400 Ziehungen" in README
    assert (MT.BETA, MT.DELTA_RUECKSTAU) == (0.2, 0.10) and MT.N_KAL == MT.N_EVAL == 20
    assert "Zufalls-Seeds" in README and "Saatwert" not in README


def test_konstanten_formelzahl_in_der_readme():
    """„in 48 Fällen“ der Vielfaches-Formel in tests/test_handbeispiele.py: 3 Grundlasten mal 4 Überlasten mal 4 Abfälle."""
    quelle = (WURZEL / "tests" / "test_handbeispiele.py").read_text(encoding="utf-8")
    assert "FAELLE_VIELFACHES" in quelle and 3 * 4 * 4 == 48 and "in 48 Fällen" in README


def test_handrechnung_der_readme_gegen_bruchrechnung():
    from fractions import Fraction as Fr

    q0 = (Fr(6500) - 5000) * Fr(1, 2)
    q1 = (Fr(6500) - 4500) * Fr(1, 2)
    v0 = q0 * (Fr(1, 2) + q0 / (5000 - 3000)) / 2
    v1 = q1 * (Fr(1, 2) + q1 / (4500 - 3000)) / 2
    assert (q0, q1, v0, v1) == (750, 1000, Fr(328125, 1000), Fr(1750, 3))
    zeilen = T.handrechnung()
    assert any("328,125" in z and "583,33" in z for z in zeilen) and any("750" in z and "1 000" in z for z in zeilen)


def test_presets_helfen_mit_den_gerechneten_zahlen():
    """Die Zahlen in PRESET_HELP gegen die Rechnung."""
    h = C.PRESET_HELP
    s = E.Settings(**C.PRESETS["Handbeispiel: Spitze 30 min, Abfall 10 %"])
    a = E.analyse(s)
    assert f"{a.hand.flaeche:.2f}".replace(".", ",") in h["Handbeispiel: Spitze 30 min, Abfall 10 %"]
    ohne = E.analyse(E.Settings(**C.PRESETS["Ohne Abfall (δ = 0)"]))
    assert f"{ohne.hand.flaeche:.3f}".replace(".", ",") in h["Ohne Abfall (δ = 0)"]
    assert a.hand.flaeche / ohne.hand.flaeche == pytest.approx(16.0 / 9.0, rel=1e-12)
    unter = E.analyse(E.Settings(**C.PRESETS["Nachfrage unter der Kapazität"]))
    assert unter.hand.flaeche == 0.0 and unter.ctm.verzoegerung < 1e-6 and "4750" in h["Nachfrage unter der Kapazität"]
    formeln = {n: EN.vielfaches_formel(C.PRESETS[n]["eps"] / 100.0, C.PRESETS[n]["delta"] / 100.0, C.PRESETS[n]["grundlast"] / 100.0)
               for n in C.PRESETS if C.PRESETS[n]["eps"] > 0 and C.PRESETS[n]["delta"] > 0}
    assert formeln["Kleine Überlast (ε = 5 %)"] == pytest.approx(4.0) and max(formeln.values()) == formeln["Kleine Überlast (ε = 5 %)"]
    assert formeln["Große Überlast, lange Spitze"] == pytest.approx(5.0 / 3.0) and "1,67" in h["Große Überlast, lange Spitze"]
    assert "4250" in h["Starker Abfall (15 %)"] and 0.85 * 5000 == 4250


# ------------------------------------------------------------------ jede Zahl im Fließtext
ERLAUBT = {
    # Konstanten des Modells (test_konstanten_der_readme)
    "0,278": "Zellenlänge", "72": "Zellen", "66": "Engpasszelle", "65": "Vorzelle", "10": "Zeitschritt, Grenzen", "5000": "Q_B", "2500": "Kapazität je Spur", "150": "ρ_j",
    "100": "v_f", "25": "ρ_c", "3": "Spuren, Ordnung", "2": "Spuren", "20": "km, Profile", "3600": "Fz·s je Fz·h", "7500": "Q_B Greenshields", "3750": "Greenshields je Spur",
    # Handbeispiel (test_handrechnung_der_readme_gegen_bruchrechnung, test_handbeispiele)
    "3000": "Grundlast", "6500": "Spitze", "30": "Minuten", "1000": "Warteschlange", "750": "Warteschlange", "328,125": "Fläche", "1750": "Fläche 1750/3", "16": "Vielfaches 16/9", "9": "Vielfaches 16/9",
    "390,0": "Abfallmodelle", "953,3": "Abfallmodelle", "946,1": "Abfallmodelle", "539,7": "Abfallmodelle", "5100": "Spitze klein", "4700": "Nachfrage klein", "64": "Zelle des Abzweigs",
    # Erzeuger (test_konstanten_seeds_profilzahlen_und_bootstrap)
    "240": "Profile je Satz", "120": "Profile", "60": "Profile", "400": "Bootstrap", "21261211": "Zufalls-Seed", "21261217": "Zufalls-Seed", "48": "Fälle der Formel", "99": "Kriterium A2",
    "0,25": "Generator", "0,70": "Generator", "0,95": "Generator", "0,12": "Generator", "0,45": "Generator", "1,45": "Generator", "5": "Minuten, Stunden, Abfall", "1": "Zählung",
    "0,6": "Grundlast, Streckenabschnitt", "0,40": "ε", "0": "Zählung", "15": "Abfall, Minuten", "0, 5, 10, 15": "Abfallwerte", "40, 20, 10, 5, 2": "Stauräume", "4": "Absatz",
    # Mikro (test_gegenprobe_mikro_abfluss_und_kalibrierung)
    "1,5": "T des Vergleichssatzes", "75": "ρ_c Greenshields", "103": "überlastete Profile im Modellvergleich", "1,4": "a des Vergleichssatzes, Grenzen", "1,6": "T des Originals", "0,73": "a des Originals", "1,67": "b des Originals und Formelwert 5/3", "2,0": "b des Vergleichssatzes", "6": "Zähler", "7": "Zähler",
    "1999": "Quelle", "2000": "Quelle", "2007": "Quelle", "2013": "Quelle", "18": "Spanne der Literatur",
    # aus Messreihen (eigene Gegenproben)
    "644": "A2 bei Hand ≥ 10", "691": "A2 bei Hand ≥ 10", "103, 109": "Profile", "115": "Profile", "0,06": "δ kalibriert", "0,10": "ε-Grenze", "0,12": "Bereich", "0,15": "Abfall", "16,2": "größter Betrag A2", "11": "Abschnitt",
    "302": "Testzahl (readme_test_counts.py; Lauf 2026-12-08: 302 bestanden)", "4,5": "Laufzeit in Minuten (266 s im Lauf)",
    "0,9": "Generator: erste Spitze ab 0,9 h (kfa_engpass.profil, c = 0,9 + 0,9 U)", "1,8": "Generator: erste Spitze bis 1,8 h", "1,2": "Generator: zweite Spitze 1,2 bis 2,0 h nach der ersten",
    "20 000": "Sicherheitsgrenze Nachlauf in Zeitschritten (kfa_engpass.lauf_engpass, max_nachlauf)", "300": "Messquerschnitt 300 m hinter dem Engpass (kfa_mikro.mikro, xd = xb + 300)",
    "0,2": "Zellenlänge des Mikro-Rückstaus in km (kfa_mikro, zelle = 200 m)", "50": "Geschwindigkeitsschwelle des Mikro-Rückstaus in km/h (kfa_mikro, schwelle_kmh)",
    "32": "Rückstau bei 2 Zellen", "0,001": "Median bei δ = 0", "0,48": "Median bei δ = 15 %", "2": "Zählung",
}


def _fliesstext():
    erzeugt = set()
    for f in T.TABELLEN.values():
        erzeugt |= set(f())
    teile = list(T.saetze().values()) + [x for q in E.kernfragen() for x in q]
    code = False
    rest = []
    for z in ZEILEN:
        if z.startswith("```"):
            code = not code
            continue
        if code or z in erzeugt or z.startswith("|") or z.startswith("###") or z.startswith("**[→"):
            continue
        for t in teile:
            z = z.replace(t, "")
        z = re.sub(r"https?://\S+", "", z)
        z = re.sub(r"`[^`]*`", "", z)
        rest.append(z)
    return "\n".join(rest)


def test_jede_zahl_im_fliesstext_ist_erlaubt():
    """Jede Zahl der README außerhalb der erzeugten Tabellen und Sätze steht in ERLAUBT (mit Begründung; die Ergebniszahlen darunter haben ihre Gegenprobe oben)."""
    zahlen = {t.strip() for t in re.findall(r"\d[\d  ,.]*\d|\d", _fliesstext())}
    unbekannt = sorted(z for z in zahlen if z not in ERLAUBT)
    assert not unbekannt, unbekannt
