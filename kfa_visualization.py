"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import numpy as np
import plotly.graph_objects as go

import kfa_constants as C
import kfa_engpass as E


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_warteschlangendiagramm(a):
    """Zufluss- und Abflusskurve der Handrechnung, abzüglich Grundlast mal Zeit, damit der Abstand sichtbar wird; die Fläche dazwischen ist die Verzögerung (Fz·h)."""
    h, h0 = a.hand, a.hand0
    l0 = a.s.l * a.qb
    t = h.zeit
    zufluss = h.zufluss_kum - l0 * t
    abfluss = h.abfluss_kum - l0 * t
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=t, y=zufluss, mode="lines", line=dict(color=C.COLOR_LINE, width=2), name="Zufluss A(t)", hovertemplate="t = %{x:.2f} h: %{y:.0f} Fz<extra></extra>"))
    fig.add_trace(go.Scatter(x=t, y=abfluss, mode="lines", line=dict(color=C.COLOR_HAND, width=2), fill="tonexty", fillcolor="rgba(192,57,43,0.18)",
                             name=f"Abfluss D(t), Fläche = {a.hand.flaeche:.1f} Fz·h".replace(".", ","), hovertemplate="t = %{x:.2f} h: %{y:.0f} Fz<extra></extra>"))
    fig.update_xaxes(title_text="Zeit (h)")
    fig.update_yaxes(title_text="Fahrzeuge abzüglich Grundlast · t")
    return _base(fig)


def front_linien(a):
    """Rückstaufront nach Rankine-Hugoniot (km in Fahrtrichtung gemessen) als Linienstücke (Zeit h, Ort km), ab der Ankunft der Spitze am Engpass: während der Spitze mit s, danach mit der Geschwindigkeit des Abbaus."""
    if not a.ueberlast or a.hand.flaeche <= 1e-9:
        return []
    x_eng = E.B0 * a.ctm.dx
    t0 = C.START_H + x_eng / C.VF                  # die Spitze erreicht den Engpass nach der freien Fahrzeit (Warteschlangendiagramm: Zeit am Engpass)
    t1 = t0 + a.s.dauer_h
    x1 = x_eng + a.front_spitze * a.s.dauer_h
    t2 = t1 + abs(x1 - x_eng) / a.front_danach if a.front_danach > 0 else t1
    return [([t0, t1], [x_eng, x1]), ([t1, t2], [x1, x_eng])]


def build_orts_zeit(a):
    """Orts-Zeit-Bild der Dichte je Spur im CTM (Fz/km), dazu die Rückstaufront aus der Handrechnung (Rankine-Hugoniot). Der Engpass liegt bei km 18,3."""
    zeiten = [z[0] for z in a.ctm.dichten]
    z = np.array([z[1] for z in a.ctm.dichten]).T
    orte = (np.arange(z.shape[0]) + 0.5) * a.ctm.dx
    fig = go.Figure(go.Heatmap(x=zeiten, y=orte, z=z, colorscale="YlOrRd", zmin=0, zmax=C.RHO_J * 0.9, colorbar=dict(title="Fz/km je Spur"),
                               hovertemplate="t = %{x:.2f} h, x = %{y:.1f} km: %{z:.0f} Fz/km<extra></extra>"))
    for xs, ys in front_linien(a):
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="black", width=2, dash="dash"), name="Front (Hand)", showlegend=False, hoverinfo="skip"))
    fig.add_hline(y=E.B0 * a.ctm.dx, line=dict(color="black", width=1, dash="dot"))
    fig.update_xaxes(title_text="Zeit (h)")
    fig.update_yaxes(title_text="Ort (km)")
    return _base(fig, 380)


def build_vielfaches(zeilen_nach_bereich):
    """Median des Vielfachen mit Standardfehler je Bereich der Überlast (x) und Abfall 5, 10, 15 % (Reihen), logarithmische Achse. `zeilen_nach_bereich`: {Bereich: {delta_pct: Zeile}}."""
    fig = go.Figure()
    farben = {5: "#9ecae1", 10: "#4c78a8", 15: "#08306b"}
    for d in C.DELTAS_TABELLE:
        namen = list(zeilen_nach_bereich)
        fig.add_trace(go.Bar(x=namen, y=[zeilen_nach_bereich[b][d]["median"] for b in namen], name=f"Abfall {d} %", marker_color=farben[d],
                             error_y=dict(type="data", array=[zeilen_nach_bereich[b][d]["se"] for b in namen], visible=True),
                             hovertemplate="%{x}: das %{y:.2f}-fache<extra></extra>"))
    fig.update_yaxes(title_text="Median des Vielfachen (log)", type="log")
    fig.update_xaxes(title_text="Überlast ε der Spitze")
    fig.update_layout(barmode="group")
    return _base(fig)


def build_modelle(zeilen):
    """Median des Vielfachen je Abfallmodell. `zeilen`: {Modell: {delta_pct: Zeile}}."""
    fig = go.Figure()
    farben = {5: "#9ecae1", 10: "#4c78a8", 15: "#08306b"}
    namen = {"schwelle": "Schwelle", "zwei": "Zwei Kapazitäten", "zeitbegrenzt": "Zeitbegrenzt (Annahme)"}
    for d in C.DELTAS_TABELLE:
        fig.add_trace(go.Bar(x=[namen[m] for m in zeilen], y=[zeilen[m][d]["median"] for m in zeilen], name=f"Abfall {d} %", marker_color=farben[d],
                             error_y=dict(type="data", array=[zeilen[m][d]["se"] for m in zeilen], visible=True), hovertemplate="%{x}: das %{y:.2f}-fache<extra></extra>"))
    fig.update_yaxes(title_text="Median des Vielfachen")
    fig.update_layout(barmode="group")
    return _base(fig)


def build_rueckstau(a):
    """Verzögerung der Engpass-Nutzer und der Abfahrer je Stauraum (Zellen zu 0,278 km), dazu der längste Rückstau."""
    ds = list(a.zeilen)
    namen = [f"{D} Zellen ({D * 0.2778:.2f} km)".replace(".", ",") for D in ds]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=namen, y=[a.zeilen[D].d_engpass_nutzer for D in ds], name="Engpass-Nutzer", marker_color=C.COLOR_CTM, hovertemplate="%{x}: %{y:.1f} Fz·h<extra></extra>"))
    fig.add_trace(go.Bar(x=namen, y=[a.zeilen[D].d_abfahrer for D in ds], name="Abfahrer", marker_color=C.COLOR_HAND, hovertemplate="%{x}: %{y:.1f} Fz·h<extra></extra>"))
    fig.update_yaxes(title_text="Verzögerung (Fz·h)")
    fig.update_xaxes(title_text="Stauraum zwischen Abfahrt und Engpass")
    fig.update_layout(barmode="stack")
    return _base(fig)
