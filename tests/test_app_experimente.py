"""Die drei Experimente der App über Streamlits AppTest (kein Browser): Standard, jedes Preset, Regler an den Rändern, Experiment 2 (Auswahlen, Live-Rechnung), Experiment 3."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import kfa_constants as C
import kfa_evaluation as E

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _texte(at, art):
    return [e.value for e in getattr(at, art)]


def _metriken(at):
    return {m.label: m.value for m in at.metric}


def test_standard_zeigt_das_handbeispiel_mit_den_handwerten():
    at = _app()
    m = _metriken(at)
    assert m["Verzögerung im CTM (Fz·h)"] == "583,33" and m["Verzögerung nach Handrechnung (Fz·h)"] == "583,33"
    assert m["Warteschlange am Ende der Spitze (Fz)"] == "1000" and m["Rückstaufront während der Spitze (km/h)"] == "-12,50"
    assert m["Länge des Rückstaus am Ende der Spitze (km)"] == "6,25" and m["Abbau danach (min)"] == "40"
    assert any("CTM 583,33 Fz·h gegen Hand 583,33 Fz·h" in t for t in _texte(at, "success"))


def test_kernfragen_der_app_sind_die_der_auswertung():
    at = _app()
    infos = _texte(at, "info")
    for _, antwort in E.kernfragen():
        assert antwort in infos


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft_und_zeigt_sein_verdikt(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, name
    p = C.PRESETS[name]
    a = E.analyse(E.Settings(**p))
    art, text = E.verdict_engpass(a)
    assert text in _texte(at, art), name
    if p["eps"] <= 0:
        assert _metriken(at)["Verzögerung nach Handrechnung (Fz·h)"] == "0,00"


@pytest.mark.parametrize("key", ["grundlast_slider", "eps_slider", "dauer_slider", "delta_slider"])
@pytest.mark.parametrize("rand", ["min", "max"])
def test_regler_am_rand_zeigt_das_verdikt_der_auswertung(key, rand):
    at = _app()
    regler = at.sidebar.slider(key=key)
    regler.set_value(regler.min if rand == "min" else regler.max).run()
    assert not at.exception, (key, rand)
    s = E.Settings(**{k.replace("_slider", ""): at.sidebar.slider(key=k).value for k in ("grundlast_slider", "eps_slider", "dauer_slider", "delta_slider")})
    art, text = E.verdict_engpass(E.analyse(s))
    assert text in _texte(at, art)


@pytest.mark.parametrize("delta", C.DELTAS_TABELLE)
@pytest.mark.parametrize("bereich", list(C.EPS_BEREICHE))
def test_experiment_2_auswahl_zeigt_das_verdikt_der_gefrorenen_reihen(delta, bereich):
    at = _app()
    at.radio(key="e2_delta").set_value(delta).run()
    at.selectbox(key="e2_bereich").set_value(bereich).run()
    assert not at.exception
    schluessel = {"alle überlasteten Profile": "alle", "kleine Überlast (ε ≤ 0,10)": "klein", "mittlere Überlast (0,10 < ε ≤ 0,25)": "mittel", "große Überlast (ε > 0,25)": "gross"}
    art, text = E.verdict_vielfaches(delta, bereich, E.vielfaches_gefroren(delta, schluessel[bereich]))
    assert text in _texte(at, art)


def test_experiment_2_live_rechnung_zeigt_ein_ergebnis_mit_dem_gewaehlten_modell():
    at = _app()
    at.number_input(key="e2_seed").set_value(7).run()
    at.selectbox(key="e2_live_modell").set_value("zwei").run()
    vorher = len(_texte(at, "info"))
    at.button(key="e2_live_knopf").click().run()
    assert not at.exception
    neu = [t for t in _texte(at, "info") + _texte(at, "warning") if "Zufalls-Seed 7" in t]
    assert neu and "zwei" in neu[0] and len(_texte(at, "info")) >= vorher


@pytest.mark.parametrize("D", C.STAURAUM_ZELLEN)
def test_experiment_3_jeder_stauraum_zeigt_das_verdikt_der_auswertung(D):
    at = _app()
    at.select_slider(key="e3_stauraum").set_value(D).run()
    assert not at.exception
    a = E.analyse_rueckstau(E.Settings(), C.DEFAULT_BETA)
    art, text = E.verdict_rueckstau(a, D)
    assert text in _texte(at, art)


@pytest.mark.parametrize("beta", [C.BETA_MIN, C.BETA_MAX])
def test_experiment_3_beta_am_rand(beta):
    at = _app()
    at.slider(key="e3_beta").set_value(beta).run()
    assert not at.exception
    art, text = E.verdict_rueckstau(E.analyse_rueckstau(E.Settings(), beta), C.DEFAULT_STAURAUM)
    assert text in _texte(at, art)


def test_experiment_3_ohne_ueberlast_gibt_die_info_ohne_rueckstau():
    at = _app()
    at.sidebar.button(key="preset_Nachfrage unter der Kapazität").click().run()
    assert not at.exception
    assert any("keine Warteschlange" in t for t in _texte(at, "info"))
