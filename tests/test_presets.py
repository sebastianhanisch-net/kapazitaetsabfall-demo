"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, Permalink; und jedes Preset zeigt, was seine Hilfe sagt."""

import numpy as np
import pytest

import kfa_constants as C
import kfa_evaluation as E
import kfa_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_slider_bounds_and_on_the_grid():
    steps = {"grundlast": C.GRUNDLAST_STEP, "eps": C.EPS_STEP, "dauer": C.DAUER_STEP, "delta": C.DELTA_STEP}
    for name, preset in C.PRESETS.items():
        for key, state_key in P.PRESET_KEYS.items():
            lo, hi = P.bounds(state_key)
            assert lo <= preset[key] <= hi, (name, key)
            assert (preset[key] - lo) % steps[key] == 0, (name, key)


def test_default_preset_is_the_first_and_equals_the_default_settings():
    assert C.DEFAULT_PRESET == next(iter(C.PRESETS))
    assert E.Settings(**C.PRESETS[C.DEFAULT_PRESET]) == E.Settings()


def test_setting_specs_cover_every_preset_key_and_have_a_default_inside_the_bounds():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    for key, spec in P.SETTING_SPECS.items():
        assert spec.lo <= spec.default <= spec.hi, key


def test_url_parameters_are_unique():
    params = [s.url_param for s in P.SETTING_SPECS.values()]
    assert len(params) == len(set(params))


def test_jedes_preset_zeigt_die_in_der_hilfe_genannte_wirkung():
    """Die Hilfe nennt je Preset die Wirkung; die Analyse muss sie bestätigen."""
    a = {name: E.analyse(E.Settings(**p)) for name, p in C.PRESETS.items()}
    for name, an in a.items():
        ueberlast = C.PRESETS[name]["eps"] > 0
        assert an.ueberlast == ueberlast, name
        assert (an.hand.flaeche > 0) == ueberlast, name                          # Gegenprobe: ohne Überlast keine Warteschlange
        assert (an.ctm.verzoegerung > 1e-6) == ueberlast, name
    assert a["Nachfrage unter der Kapazität"].hand.flaeche == 0.0 and a["Nachfrage unter der Kapazität"].ctm.abfall_schritte == 0
    assert a["Ohne Abfall (δ = 0)"].ctm.abfall_schritte == 0
    for name in ("Handbeispiel: Spitze 30 min, Abfall 10 %", "Kleine Überlast (ε = 5 %)", "Große Überlast, lange Spitze", "Starker Abfall (15 %)"):
        assert a[name].ctm.abfall_schritte > 0 and a[name].vielfaches_ctm > 1.0, name
    viel = {n: an.vielfaches_ctm for n, an in a.items() if not np.isnan(an.vielfaches_ctm)}
    assert max(viel, key=viel.get) == "Kleine Überlast (ε = 5 %)"                # „am stärksten“ in der Hilfe


def test_presets_unterscheiden_sich_im_ergebnis():
    """Kein Preset ist ein Zwilling eines anderen: die Zeitreihen der Handrechnung (Warteschlange) sind paarweise verschieden."""
    reihen = {name: E.analyse(E.Settings(**p)).hand.warteschlange for name, p in C.PRESETS.items()}
    namen = list(reihen)
    for i, a in enumerate(namen):
        for b in namen[i + 1:]:
            ra, rb = reihen[a], reihen[b]
            gleich = len(ra) == len(rb) and np.allclose(ra, rb)
            assert not gleich, (a, b)


@pytest.mark.parametrize("state_key", list(P.SETTING_SPECS))
def test_permalink_wert_wird_auf_die_reglergrenzen_begrenzt(state_key, monkeypatch):
    """Ein Wert außerhalb der Grenzen in der Adresszeile wird auf die Grenze gesetzt, ein ungültiger Text ignoriert."""
    spec = P.SETTING_SPECS[state_key]
    state, qp = {}, {}
    monkeypatch.setattr(P.st, "session_state", state)
    monkeypatch.setattr(P.st, "query_params", qp)
    qp[spec.url_param] = "999999999"
    P.load_permalink_settings()
    assert state[state_key] == spec.hi
    state.clear()
    qp[spec.url_param] = "-999999999"
    P.load_permalink_settings()
    assert state[state_key] == spec.lo
    state.clear()
    qp[spec.url_param] = "abc"
    P.load_permalink_settings()
    assert state_key not in state


def test_preset_anwenden_setzt_jeden_regler(monkeypatch):
    state = {"grundlast_slider": 30, "eps_slider": -10, "dauer_slider": 120, "delta_slider": 0}
    monkeypatch.setattr(P.st, "session_state", state)
    P.apply_preset("Starker Abfall (15 %)")
    assert (state["grundlast_slider"], state["eps_slider"], state["dauer_slider"], state["delta_slider"]) == (60, 30, 30, 15)
    assert P.aktives_preset() == "Starker Abfall (15 %)"
    state["delta_slider"] = 14
    assert P.aktives_preset() is None


def test_preset_ohne_wert_setzt_den_standard(monkeypatch):
    """Ein Preset, das einen Regler nicht nennt, setzt dessen Standardwert (kein Rest vom vorigen Preset)."""
    state = {"grundlast_slider": 30, "eps_slider": -10, "dauer_slider": 120, "delta_slider": 3}
    monkeypatch.setattr(P.st, "session_state", state)
    monkeypatch.setitem(C.PRESETS, "Nur δ", {"delta": 7})
    P.apply_preset("Nur δ")
    assert state == {"grundlast_slider": C.DEFAULT_GRUNDLAST, "eps_slider": C.DEFAULT_EPS, "dauer_slider": C.DEFAULT_DAUER, "delta_slider": 7}
