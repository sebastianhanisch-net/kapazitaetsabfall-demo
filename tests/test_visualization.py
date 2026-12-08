"""Abbildungen: jede Achse gesperrt, die erwarteten Kurven sind da, die Zahlen in den Kurven stimmen mit der Analyse überein (kein leeres Diagramm)."""

import numpy as np
import pytest

import kfa_constants as C
import kfa_engpass as EN
import kfa_evaluation as E
import kfa_messreihen as M
import kfa_visualization as V


def _gesperrt(fig):
    achsen = [fig.layout[k] for k in fig.layout if k.startswith(("xaxis", "yaxis"))]
    assert achsen and all(a.fixedrange is True for a in achsen)


@pytest.fixture(scope="module")
def standard():
    return E.analyse(E.Settings())


def test_warteschlangendiagramm_hat_zwei_kurven_und_die_flaeche_im_namen(standard):
    fig = V.build_warteschlangendiagramm(standard)
    _gesperrt(fig)
    assert [t.name for t in fig.data] == ["Zufluss A(t)", "Abfluss D(t), Fläche = 583,3 Fz·h"]
    zufluss, abfluss = np.array(fig.data[0].y), np.array(fig.data[1].y)
    assert np.all(zufluss >= abfluss - 1e-9)                                         # Abfluss kumuliert nie über dem Zufluss
    t = np.array(fig.data[0].x)
    assert float(np.sum(0.5 * (zufluss - abfluss)[1:] * np.diff(t) + 0.5 * (zufluss - abfluss)[:-1] * np.diff(t))) == pytest.approx(standard.hand.flaeche, rel=1e-6)


def test_orts_zeit_bild_hat_die_dichten_und_die_front_aus_der_handrechnung(standard):
    fig = V.build_orts_zeit(standard)
    _gesperrt(fig)
    z = np.array(fig.data[0].z)
    assert z.shape[0] == EN.N_ZELLEN and z.shape[1] == len(standard.ctm.dichten) and np.isfinite(z).all() and z.min() >= -1e-9 and z.max() <= C.RHO_J + 1e-9
    assert len(fig.data) == 3                                                          # Heatmap und zwei Linienstücke der Front


def test_frontlinie_beginnt_bei_der_ankunft_der_spitze_und_liegt_im_ctm_auf_der_front(standard):
    """Die Linie der Handrechnung liegt im Orts-Zeit-Bild auf der Front der Dichten (zwei Zellen Toleranz)."""
    (zeit, ort), _ = V.front_linien(standard)
    x_eng = EN.B0 * standard.ctm.dx
    assert zeit[0] == pytest.approx(C.START_H + x_eng / C.VF) and ort[0] == pytest.approx(x_eng)
    assert ort[1] == pytest.approx(x_eng - 12.5 * standard.s.dauer_h)
    for t_h, dichte in standard.ctm.dichten:
        if zeit[0] + 0.08 < t_h < zeit[1] - 0.02:
            erwartet = (x_eng - (ort[0] + (ort[1] - ort[0]) * (t_h - zeit[0]) / (zeit[1] - zeit[0]))) / standard.ctm.dx
            kette = 0
            for i in range(EN.B0 - 1, -1, -1):
                if dichte[i] > EN.fd_standard().rho_c * 1.00001:
                    kette += 1
                else:
                    break
            assert abs(kette - erwartet) <= 2.0, (t_h, kette, erwartet)


def test_frontlinie_fehlt_ohne_ueberlast():
    assert V.front_linien(E.analyse(E.Settings(eps=-5))) == []
    assert len(V.build_orts_zeit(E.analyse(E.Settings(eps=-5))).data) == 1           # nur die Heatmap


def test_vielfaches_balken_haben_je_abfall_eine_reihe_mit_standardfehlern():
    zeilen = {name: {d: M.vielfaches_zeile("a", d / 100.0, key) for d in C.DELTAS_TABELLE} for name, key in (("alle", "alle"), ("klein", "klein"), ("gross", "gross"))}
    fig = V.build_vielfaches(zeilen)
    _gesperrt(fig)
    assert [t.name for t in fig.data] == [f"Abfall {d} %" for d in C.DELTAS_TABELLE] and fig.layout.yaxis.type == "log"
    assert list(fig.data[1].x) == ["alle", "klein", "gross"] and fig.data[1].y[1] == pytest.approx(zeilen["klein"][10]["median"])
    assert list(fig.data[1].error_y.array) == pytest.approx([zeilen[b][10]["se"] for b in zeilen])


def test_modellbalken_haben_drei_modelle_je_reihe():
    zeilen = {m: {d: M.modell_zeile(m, d / 100.0) for d in C.DELTAS_TABELLE} for m in C.ABFALL_MODELLE_APP}
    fig = V.build_modelle(zeilen)
    _gesperrt(fig)
    assert list(fig.data[0].x) == ["Schwelle", "Zwei Kapazitäten", "Zeitbegrenzt (Annahme)"]
    assert list(fig.data[1].y) == pytest.approx([zeilen[m][10]["median"] for m in zeilen])


def test_rueckstau_balken_stapeln_nutzer_und_abfahrer(standard):
    a = E.analyse_rueckstau(E.Settings(), 20)
    fig = V.build_rueckstau(a)
    _gesperrt(fig)
    assert [t.name for t in fig.data] == ["Engpass-Nutzer", "Abfahrer"] and fig.layout.barmode == "stack"
    assert list(fig.data[0].y) == pytest.approx([a.zeilen[D].d_engpass_nutzer for D in a.zeilen])
    assert list(fig.data[1].y) == pytest.approx([a.zeilen[D].d_abfahrer for D in a.zeilen]) and fig.data[1].y[-1] > 0
    assert fig.data[0].x[0] == "2 Zellen (0,56 km)"
