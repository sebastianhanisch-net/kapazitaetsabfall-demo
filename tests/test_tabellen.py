"""Eingefrorene Messreihen (data/kfa_*.json): vollständig, ohne nan, Zufalls-Seeds und Profilzahlen wie im Erzeuger; eine Teilmenge wird mit `tools/kfa_make_tables.py` neu gerechnet."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "tools"))

import kfa_make_tables as MT  # noqa: E402


def _alle_zahlen(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from _alle_zahlen(v)
    elif isinstance(x, list):
        for v in x:
            yield from _alle_zahlen(v)
    elif isinstance(x, (int, float)) and not isinstance(x, bool):
        yield x


def _lesen(name):
    return json.loads((WURZEL / "data" / f"kfa_{name}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", list(MT.TEILE))
def test_datei_ist_da_und_hat_nur_endliche_zahlen(name):
    pfad = WURZEL / "data" / f"kfa_{name}.json"
    assert pfad.is_file()
    daten = json.loads(pfad.read_text(encoding="utf-8"))
    assert daten and all(np.isfinite(z) for z in _alle_zahlen(daten))
    assert b"\r\n" not in pfad.read_bytes()                       # LF, auch unter Windows
    assert pfad.stat().st_size < 400_000


def test_seeds_und_profilzahlen_der_dateien_stimmen_mit_dem_erzeuger_ueberein():
    g = _lesen("handformel")
    assert g["seeds"]["a"] == MT.SEEDS["satz_a"] and g["seeds"]["b"] == MT.SEEDS["satz_b"] and g["seeds"]["greenshields"] == MT.SEEDS["greenshields"]
    for n in ("a", "b"):
        assert len(g["saetze"][n]["eps"]) == MT.N_PROFILE[f"satz_{n}"] == 240
    assert _lesen("modelle")["seed"] == MT.SEEDS["modelle"] and len(_lesen("modelle")["profile"]["eps"]) == MT.N_PROFILE["modelle"]
    assert _lesen("rueckstau")["seed"] == MT.SEEDS["rueckstau"] and len(_lesen("rueckstau")["profile"]["eps"]) == MT.N_PROFILE["rueckstau"]
    m = _lesen("mikro")
    assert m["seeds"] == {"kalibrierung": MT.SEEDS["mikro_kal"], "bewertung": MT.SEEDS["mikro_eval"]}
    assert m["profile_je_zelle"] == {"kalibrierung": 20, "bewertung": 20}


def test_seeds_folgen_der_regel_basis_plus_100000_mal_stuecknummer():
    """Zufalls-Seeds dieser Demo: 21061210 + 100000 · 2 + k mit k = 1 bis 7 (AUFTRAG-BAU)."""
    assert sorted(MT.SEEDS.values()) == [21261210 + k for k in range(1, 8)]


def test_konvergenz_hat_zwei_zellzahlen_mit_gleichen_profilen():
    k = _lesen("handformel")["konvergenz"]
    assert k["profile"] == MT.N_KONVERGENZ == 60
    assert len(k["36"]) == len(k["72"]) and len(k["72"]) > 0


def test_erzeuger_pruefung_rechnet_eine_teilmenge_neu_und_findet_keine_abweichung(capsys):
    """`--check` des Erzeugers: erste Profile beider Sätze, Modelle, Rückstau, Greenshields und eine Mikro-Zelle."""
    assert MT.pruefen(n=4) == 0
    assert " 0 Fehler" in capsys.readouterr().out


def test_erzeuger_pruefung_meldet_eine_veraenderte_datei(tmp_path, monkeypatch, capsys):
    """Gegenprobe: wird eine Zahl in einer Datei verändert, schlägt die Prüfung an (sonst wäre sie wirkungslos)."""
    import shutil

    shutil.copytree(WURZEL / "data", tmp_path / "data")
    pfad = tmp_path / "data" / "kfa_handformel.json"
    d = json.loads(pfad.read_text(encoding="utf-8"))
    d["saetze"]["a"]["eps"][1] += 0.5
    pfad.write_text(json.dumps(d), encoding="utf-8")
    monkeypatch.setattr(MT, "DATA", tmp_path / "data")
    assert MT.pruefen(n=4) == 1
    assert "handformel/a" in capsys.readouterr().out
