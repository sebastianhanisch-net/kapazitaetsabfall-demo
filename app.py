"""Engpass und Kapazitätsabfall - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Eine Strecke mit einem Engpass, eine Nachfragespitze, die ihn überlastet: Warteschlangendiagramm (Handrechnung) gegen das Zelltransmissionsmodell (CTM), und was ein
Kapazitätsabfall (Annahme, keine Messung) an der Verzögerung ändert. Alle Daten sind erfunden. Aufbau nach DEMO-PLAYBOOK §2; Messreihen in data/, erzeugt von tools/kfa_make_tables.py.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import streamlit as st

import kfa_constants as C
import kfa_evaluation as E
import kfa_messreihen as M
from kfa_layout import dunkles_design, kopf_css
from kfa_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    sidebar_presets,
    sync_query_params,
)
from kfa_visualization import build_modelle, build_orts_zeit, build_rueckstau, build_vielfaches, build_warteschlangendiagramm

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Engpass und Kapazitätsabfall – Sebastian Hanisch", layout="wide")

dez, sig, prozent = E.dez, E.sig, E.prozent


@st.cache_data(show_spinner=False)
def _analyse(settings):
    return E.analyse(settings)


@st.cache_data(show_spinner=False)
def _rueckstau(settings, beta_pct):
    return E.analyse_rueckstau(settings, beta_pct)


@st.cache_data(show_spinner=False)
def _live(seed, modus):
    return E.live_vielfaches(seed, modus)


@st.cache_data(show_spinner=False)
def _kleine():
    return E.kleine_warteschlangen()


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in kfa_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🚧 Engpass und Kapazitätsabfall")
st.markdown(
    """
Eine Strecke verengt sich von 3 auf 2 Spuren, und eine **Nachfragespitze** liegt über der **Kapazität** des Engpasses: Es entsteht ein **Rückstau**. Die **Handrechnung** am
**Warteschlangendiagramm** (Fläche zwischen Zufluss- und Abflusskurve) und das **Zelltransmissionsmodell** (englisch Cell Transmission Model, **CTM**) rechnen dieselbe **Verzögerung** in Fahrzeugstunden.
Gemessen wird, wie genau die Handrechnung ist, und was ein **Kapazitätsabfall** (englisch capacity drop: der Engpass lässt, solange er eine Warteschlange abarbeitet, weniger Fahrzeuge durch) ändert.
Der Abfall ist hier eine **Annahme**, keine Messung; die Messreihen sind **vorgerechnet** und stehen in der README.

*Alle Zahlen sind Annahmen und erfundene Daten; das Anwendungsbeispiel ist eine Autobahnstrecke mit einem Engpass. Das ist ein Lehrmodell, keine Verkehrsplanung und keine Beratung.*

Weiter unten: **🎯 Ergebnis**, **❓ Drei Kernfragen**, **🔬 Experimente 1 bis 3**, **Mikro gegen Makro**, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**. Eine Fassung ohne Formeln öffnet **💬 In einfachen Worten**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/kapazitaetsabfall-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Eine Strecke verengt sich an einem Engpass von drei auf zwei Spuren. Kommt zeitweise mehr Verkehr an, als der Engpass durchlässt, bildet sich eine Schlange, und alle Fahrzeuge zusammen verlieren Zeit: die **Verzögerung**. Ein **Kapazitätsabfall** heißt: Solange der Engpass eine Schlange abarbeitet, lässt er weniger Fahrzeuge pro Stunde durch als vorher. Dann wächst die Schlange schneller und baut sich langsamer ab.

Die Demo rechnet die Verzögerung zweimal, von Hand am Warteschlangendiagramm und im Zelltransmissionsmodell. Sie misst, wie gut die Handrechnung passt und um das Wievielfache der Abfall die Verzögerung steigert. Die Antwort ist keine einzelne Zahl: Sie hängt an der Überlast (wie weit die Spitze über der Kapazität liegt) und am angenommenen Modell des Abfalls. Der Abfall ist hier eine Annahme, keine Messung, und alle Zahlen sind erfundene Daten eines Lehrmodells.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/kapazitaetsabfall-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert der Engpass mit Kapazitätsabfall", expanded=True):
    st.markdown(
        r"""
1. **Engpass.** Je Spur gilt ein Dreiecks-Fundamentaldiagramm (freie Fahrt mit $v_f = 100$ km/h bis $\rho_c = 25$ Fz/km, Kapazität 2500 Fz/h, Rückwärtswelle $w = 20$ km/h, Staudichte
   $\rho_j = 150$ Fz/km). Vor und hinter dem Engpass liegen 3 Spuren, im Engpass 2: die Kapazität ist $Q_B = 5000$ Fz/h. Liegt die Nachfrage darüber, wächst eine Warteschlange.
2. **Kapazitätsabfall.** Arbeitet der Engpass eine Warteschlange ab, ist sein Abfluss $(1 - \delta)\,Q_B$. $\delta$ = 0 bis 15 % ist eine **Annahme**; in der Literatur stehen je Stelle etwa 3 bis 18 %
   (so die Einleitung von Han u. a., nur Teile über eine automatische Zusammenfassung gelesen); an einer Stelle schwankt er im Zeitverlauf (Chung u. a. 2007, bei Han u. a. zitiert). Es gibt keinen festen Wert.
3. **Warteschlangendiagramm.** Die Handrechnung zählt Zufluss $A(t)$ und Abfluss $D(t)$; die Fläche dazwischen ist die **Verzögerung** in Fahrzeugstunden (Fz·h). Die Front des Rückstaus läuft nach
   **Rankine-Hugoniot** gegen die Fahrtrichtung.
4. **CTM.** Dieselbe Strecke in 72 Rechenzellen zu je 0,278 km, Zeitschritt $\Delta t = 10$ s, CFL-Zahl 1 (Rechenzellen, keine Zellularautomaten). Bei Abfall sind in der Engpasszelle Senden und Empfangen auf $(1 - \delta)\,Q_B$ gekappt: Sie nimmt nur so viel auf und gibt auch nur so viel weiter.
   Verglichen wird die Verzögerung in derselben Zähleinheit: Zeit im System minus freie Fahrzeit, einschließlich der Warteschlange am Zugang.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen. (Sie gilt für die Spitze in der Seitenleiste.)")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Rechteckspitze (Experiment 1 und 3)**")
    grundlast = st.slider("Grundlast (% von Q_B)", *bounds("grundlast_slider"), step=C.GRUNDLAST_STEP, key="grundlast_slider",
                          help="Nachfrage vor und nach der Spitze, in Prozent der Engpasskapazität Q_B = 5000 Fz/h. Die Grundlast hält bis zum Abbau der Warteschlange an.")
    eps = st.slider("Überlast der Spitze ε (% über Q_B)", *bounds("eps_slider"), step=C.EPS_STEP, key="eps_slider",
                    help="Spitze = (1 + ε) · Q_B. Negativ: die Spitze liegt unter Q_B, es entsteht keine Warteschlange.")
    dauer = st.slider("Dauer der Spitze (min)", *bounds("dauer_slider"), step=C.DAUER_STEP, key="dauer_slider", help="Die Spitze beginnt nach 30 Minuten.")
    delta = st.slider("Kapazitätsabfall δ (% von Q_B)", *bounds("delta_slider"), step=C.DELTA_STEP, key="delta_slider",
                      help="Der Abfluss des Engpasses ist (1 − δ) Q_B, solange er eine Warteschlange abarbeitet. Eine Annahme, keine Messung.")

sync_query_params({"grundlast_slider": int(grundlast), "eps_slider": int(eps), "dauer_slider": int(dauer), "delta_slider": int(delta)})

settings = E.Settings(int(grundlast), int(eps), int(dauer), int(delta))
a = _analyse(settings)

# --- Ergebnis (Experiment 1) --------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.subheader("🔬 Experiment 1: Warteschlangendiagramm gegen CTM")
st.caption(f"Grundlast {E.tsd(settings.l * a.qb)} Fz/h, Spitze {E.tsd((1 + settings.e) * a.qb)} Fz/h über {settings.dauer} min ab Minute 30, Q_B = {E.tsd(a.qb)} Fz/h, "
           f"Abfluss bei Warteschlange {E.tsd(a.mu)} Fz/h.")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Verzögerung im CTM (Fz·h)", dez(a.ctm.verzoegerung, 2))
m2.metric("Verzögerung nach Handrechnung (Fz·h)", dez(a.hand.flaeche, 2))
m3.metric("CTM gegen Hand", "–" if a.hand.flaeche <= 1e-9 else E.vz(a.abweichung, 2), help="(CTM − Hand) / Hand.")
m4.metric("Vielfaches gegen ohne Abfall (CTM)", "–" if a.vielfaches_ctm != a.vielfaches_ctm else f"{dez(a.vielfaches_ctm, 2)}-fach",
          help="Verzögerung im CTM mit Abfall geteilt durch die ohne Abfall; ohne Abfall oder ohne Überlast nicht definiert.")
st.plotly_chart(build_warteschlangendiagramm(a), width="stretch", key="queue_chart")
st.caption("Warteschlangendiagramm der Handrechnung. Gezeichnet ist die Zählkurve abzüglich Grundlast mal Zeit, damit der Abstand sichtbar wird; der Abstand zwischen Zufluss und Abfluss "
           "ist die Warteschlange, die rote Fläche die Verzögerung.")
st.plotly_chart(build_orts_zeit(a), width="stretch", key="space_time_chart")
st.caption("Orts-Zeit-Bild des CTM: Dichte je Spur in Fz/km. Gestrichelt: Rückstaufront der Handrechnung (Rankine-Hugoniot) während der Spitze und beim Abbau; gepunktet: der Engpass bei km 18,3.")
if a.ueberlast and a.hand.flaeche > 1e-9:
    f1, f2, f3, f4 = st.columns(4)
    f1.metric("Warteschlange am Ende der Spitze (Fz)", dez(a.warteschlange_ende_spitze, 0))
    f2.metric("Rückstaufront während der Spitze (km/h)", dez(a.front_spitze, 2), help="Negativ: gegen die Fahrtrichtung.")
    f3.metric("Länge des Rückstaus am Ende der Spitze (km)", dez(a.rueckstau_ende_spitze_km, 2))
    f4.metric("Abbau danach (min)", dez(a.abbau_h * 60.0, 0), help="Minuten vom Ende der Spitze bis die Warteschlange der Handrechnung leer ist.")
kind, text = E.verdict_engpass(a)
getattr(st, kind)(text)

# --- Kernfragen ----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Drei Kernfragen")
st.caption("Die Antworten stammen aus den eingefrorenen Messreihen (data/, Zufalls-Seeds und Bedingungen in der README); gemessen in dieser Demo, an erfundenen Daten, über diesen Profilgenerator.")
for frage, antwort in E.kernfragen():
    st.markdown(f"**{frage}**")
    st.info(antwort)

st.markdown("---")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Um das Wievielfache steigt die Verzögerung? Überlast und Abfallmodell")
st.markdown(
    "Ein Abfall von 5, 10 oder 15 % vervielfacht die Verzögerung **je nach Überlast sehr verschieden**: Für eine Rechteckspitze mit Grundlast $l$ (Anteil von $Q_B$) und Überlast $\\varepsilon$ gilt "
    "das Vielfache $(\\varepsilon + \\delta)/\\varepsilon \\cdot (1 - l)/(1 - l - \\delta)$, **solange die Grundlast bis zum Abbau der Warteschlange anhält**. Je kleiner die Überlast, desto größer das Vielfache."
)
st.markdown(f"**Die Formel** bei Grundlast {settings.grundlast} % (Seitenleiste), unabhängig von der Dauer der Spitze:")
tab = E.formel_tabelle(settings.grundlast)
st.dataframe(
    {"Überlast ε": [f"{r['eps']} %" for r in tab], **{f"Abfall {d} %": [f"{dez(r['werte'][i], 2)}-fach" for r in tab] for i, d in enumerate(C.DELTAS_TABELLE)}},
    hide_index=True, width="stretch",
)

st.markdown("**Gemessen** an 240 erfundenen Profilen je Satz (zwei Sätze mit verschiedenen Zufalls-Seeds; Rechenweise und Profilgenerator in der README), Median über die überlasteten Profile (Vielfaches im CTM mit dem Modell Schwelle), ± Standardfehler:")
col_a, col_b = st.columns(2)
delta_wahl = col_a.radio("Abfall δ", C.DELTAS_TABELLE, index=1, format_func=lambda d: f"{d} %", key="e2_delta", horizontal=True)
bereich_wahl = col_b.selectbox("Überlast ε der Spitze (größte Nachfrage über Q_B)", list(C.EPS_BEREICHE), key="e2_bereich")
bereich_schluessel = {"alle überlasteten Profile": "alle", "kleine Überlast (ε ≤ 0,10)": "klein", "mittlere Überlast (0,10 < ε ≤ 0,25)": "mittel", "große Überlast (ε > 0,25)": "gross"}
zeilen_bereiche = {}
for name, key in bereich_schluessel.items():
    zeilen_bereiche[name] = {d: M.vielfaches_zeile("a", d / 100.0, key) for d in C.DELTAS_TABELLE}
tabellen_zeilen = []
for satz, satz_name in (("a", "A"), ("b", "B")):
    for name, key in bereich_schluessel.items():
        z5, z10, z15 = (M.vielfaches_zeile(satz, d / 100.0, key) for d in C.DELTAS_TABELLE)
        tabellen_zeilen.append((satz_name, name, z5["n"], *(f"{dez(z['median'], 2)} ± {dez(z['se'], 2)}" for z in (z5, z10, z15))))
st.plotly_chart(build_vielfaches(zeilen_bereiche), width="stretch", key="multiple_chart")
st.caption("Profilsatz A, logarithmische Achse; Fehlerbalken: Standardfehler des Medians (Bootstrap).")
st.dataframe(
    {"Satz": [r[0] for r in tabellen_zeilen], "Überlast": [r[1] for r in tabellen_zeilen], "überlastete Profile": [r[2] for r in tabellen_zeilen],
     "Abfall 5 %": [r[3] for r in tabellen_zeilen], "Abfall 10 %": [r[4] for r in tabellen_zeilen], "Abfall 15 %": [r[5] for r in tabellen_zeilen]},
    hide_index=True, width="stretch",
)
kind, text = E.verdict_vielfaches(delta_wahl, bereich_wahl, E.vielfaches_gefroren(delta_wahl, bereich_schluessel[bereich_wahl]))
getattr(st, kind)(text)
st.warning(E.falle_schlagzeile())

st.markdown("**Hängt das Vielfache am Abfallmodell?** Vier Modelle des Abfalls (Annahmen): *Schwelle* (zustandslos: der Abfall wirkt, solange die Nachfrage an den Engpass über $Q_B$ liegt), "
            "*Zwei Kapazitäten* (Nachbau der Idee von Srivastava und Geroliminis, nicht ihres Verfahrens: der Abfall wirkt, solange die Vorzelle gestaut ist), *Zeitbegrenzt* (**reine Annahme**: "
            f"der Abfall dauert höchstens 15 Minuten je Rückstau) und *Hysterese* (nur im Test; {E.hysterese_satz()}). Gleiche 150 Profile für alle Modelle.")
zeilen_modelle = {m: {d: M.modell_zeile(m, d / 100.0) for d in C.DELTAS_TABELLE} for m in C.ABFALL_MODELLE_APP}
st.plotly_chart(build_modelle(zeilen_modelle), width="stretch", key="model_chart")
st.dataframe(
    {"Modell": [C.MODELL_NAMEN[m] for m in C.ABFALL_MODELLE_APP],
     **{f"Abfall {d} %": [f"{dez(zeilen_modelle[m][d]['median'], 2)} ± {dez(zeilen_modelle[m][d]['se'], 2)}" for m in C.ABFALL_MODELLE_APP] for d in C.DELTAS_TABELLE}},
    hide_index=True, width="stretch",
)
kind, text = E.verdict_modelle(delta_wahl)
getattr(st, kind)(text)

with st.expander("Wann gilt die Formel nicht? Der Messhorizont"):
    st.markdown("Rechteckspitze mit $\\varepsilon$ = 0,40 auf Grundlast 0,6 $Q_B$, Abfall 10 %, Modell Schwelle. Die Formel setzt voraus, dass die Grundlast bis zum Abbau der Warteschlange anhält. "
                "Endet die Nachfrage früher (hier 1 Stunde nach der Spitze, danach Zufluss 0), ist die Warteschlange noch nicht abgebaut und das gemessene Vielfache liegt unter der Formel. "
                "Die letzte Spalte zählt die längste Kette gestauter Zellen vor dem Engpass im Lauf „Grundlast bis zum Abbau“ (die Zugangswarteschlange zählt nicht dazu): "
                "Bei der Spitze von 120 Minuten füllt der Rückstau alle Zellen vor dem Engpass, die Formel trifft trotzdem.")
    st.dataframe(E.horizont_tabelle(), hide_index=True, width="stretch")

with st.expander("Beispiel kleiner Warteschlangen: Zwei Kapazitäten gegen Schwelle und Hand"):
    kind, text = E.verdict_kleine_warteschlangen(_kleine())
    getattr(st, kind)(text)

with st.expander(f"{C.LIVE_PROFILE} Profile live nachrechnen"):
    st.caption(f"{C.LIVE_PROFILE} Profile, je ein Lauf ohne Abfall und mit 5, 10, 15 % im gewählten Modell: rund 3 Sekunden. Der Median aus so wenigen Profilen streut stark; die eingefrorene Reihe oben hat 240.")
    live_seed = st.number_input("Zufalls-Seed der Profile", 0, C.ZUFALLS_SEED_MAX, C.DEFAULT_ZUFALLS_SEED, step=1, key="e2_seed")
    live_modell = st.selectbox("Abfallmodell", C.ABFALL_MODELLE_APP, format_func=lambda m: C.MODELL_NAMEN[m], key="e2_live_modell")
    if st.button("Live rechnen", key="e2_live_knopf"):
        with st.spinner("rechne 12 Profile × 4 Läufe (rund 3 Sekunden)"):
            r = _live(int(live_seed), live_modell)
        kind, text = E.verdict_live(r, int(live_seed), live_modell)
        getattr(st, kind)(text)

st.markdown("---")

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Rückstau auf die Zufahrt (Konstruktion mit Rechenprobe)")
st.markdown(
    "Zwischen einer Abfahrt und dem Engpass liegt ein **Stauraum** von $D$ Zellen zu 0,278 km. Der Anteil $\\beta$ der Fahrzeuge verlässt an der Abfahrt die Strecke; "
    "die anderen (die **Engpass-Nutzer**) fahren weiter. Die Abfahrt ist als **FIFO-Abzweig** gebaut: Ist die Zelle vor der Abfahrt gestaut, hält der Strom Abfahrer und Engpass-Nutzer gemeinsam. "
    "Das ist eine **Konstruktion**; die Abfahrt hat keine eigene Kapazitätsgrenze. Dass die Verzögerung der Engpass-Nutzer nicht vom Stauraum abhängt, folgt aus dieser Bauweise und ist **kein Test** einer Hypothese; "
    "gemessen wird nur, wie oft der Rückstau die Abfahrt erreicht und was die Abfahrer verlieren. Spitze und Abfall wie in der Seitenleiste."
)
c1, c2 = st.columns(2)
stauraum = c1.select_slider("Stauraum D (Zellen)", options=list(C.STAURAUM_ZELLEN), value=C.DEFAULT_STAURAUM, key="e3_stauraum", help="Je Zelle 0,278 km; D = 2 sind 0,56 km, D = 40 sind 11,11 km.")
beta_pct = c2.slider("Anteil der Abfahrer β (%)", C.BETA_MIN, C.BETA_MAX, C.DEFAULT_BETA, step=C.BETA_STEP, key="e3_beta")
r3 = _rueckstau(settings, int(beta_pct))
if a.ueberlast:
    st.plotly_chart(build_rueckstau(r3), width="stretch", key="exit_chart")
    st.caption("Je Stauraum ein Lauf mit der Spitze der Seitenleiste. Gestapelt: Verzögerung der Engpass-Nutzer und der Abfahrer in Fz·h.")
kind, text = E.verdict_rueckstau(r3, int(stauraum))
getattr(st, kind)(text)
if a.ueberlast and r3.hand_nutzer > 1e-9:
    fehler = E.rechenfehler_beispiel(r3, int(stauraum))
    st.markdown(f"**Rechenfehler-Beispiel.** Wendet man die Handformel mit der Gesamtnachfrage statt mit der der Engpass-Nutzer an, ergibt sie {dez(fehler['hand_gesamt'], 1)} Fz·h gegen gemessen "
                f"{dez(fehler['ctm_gesamt'], 1)} Fz·h Gesamtverzögerung im CTM (Engpass-Nutzer plus Abfahrer; Faktor {dez(fehler['faktor'], 2)}). Das zeigt nur, dass eine falsche Formel falsch ist.")
st.markdown("**Eingefroren: 120 Profile je Stauraum** (β = 20 %, Abfall 10 %, Modell Schwelle):")
st.dataframe(E.rueckstau_tabelle(), hide_index=True, width="stretch")
st.caption("Die Vorhersage „Rückstau der Handrechnung länger als der Stauraum“ übertreibt (sie sagt Rückstau voraus, wo das CTM keinen zeigt) und übersieht keinen Fall; Zählung in der README. "
           "Ob Abfahrer in einer wirklichen Anlage einen Teil der Verzögerung der Engpass-Nutzer verursachen oder die Abfahrt blockieren, sagt dieses Modell nicht.")

st.markdown("---")

# --- Mikro gegen Makro ---------------------------------------------------------------------------------------------------------------------

st.subheader("Mikro gegen Makro: Absatz mit eingefrorenen Zahlen")
st.markdown(
    "Einzelne Fahrzeuge im **Intelligent Driver Model** (IDM) auf 10 km mit einem Engpass von 0,6 bis 1,4 km gegen ein CTM mit dem aus demselben IDM abgeleiteten Gleichgewichts-Diagramm (anderes Diagramm als das Dreieck oben: "
    f"{E.tsd(M.mikro_zelle('vergleich', 'zeitluecke')['kapazitaet_fd'])} bzw. {E.tsd(M.mikro_zelle('original', 'zeitluecke')['kapazitaet_fd'])} Fz/h je Spur). Zwei Parametersätze und zwei Arten des Engpasses; "
    "je Zelle 20 Profile zur Kalibrierung und 20 zur Bewertung (getrennte Zufalls-Seeds). In den Zellen mit Wunschgeschwindigkeit bildet sich fast kein Rückstau: dort ist der Abfall nicht messbar, die Zeilen prüfen nur die Verlangsamung. "
    "Die Abweichung (CTM − Mikro) / Mikro bezieht sich auf die Verzögerung je Bewertungsprofil (nur Profile mit Mikro-Verzögerung über 2 Fz·h); die Spalte „Rückstau“ zählt die 20 Bewertungsprofile, "
    "„auswertbar“ im Text unter der Tabelle die Kalibrierprofile (Rechenweise in der README)."
)
st.dataframe(E.mikro_dataframe(), hide_index=True, width="stretch")
kind, text = E.verdict_mikro()
getattr(st, kind)(text)
st.caption("Die Rangkorrelation liegt in allen Zeilen nahe 1 und trennt die Varianten kaum; entscheidend ist die Größe. Parameter des Originalaufsatzes: Tabelle I bei Treiber, Hennecke und Helbing (2000), nur Teile über eine automatische Zusammenfassung gelesen, "
           "nicht im Volltext; vor Veröffentlichung am Original prüfen. Der Vergleichssatz ist ein eigener Satz, keine Quelle.")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Der Abfall ist eine Annahme von 0 bis 15 % mit scharfer Schwelle** | In der Literatur ist er an einer Stelle zeitlich veränderlich (Chung u. a. 2007); die scharfe Schwelle ist eine Modellannahme dieser Demo. Die Wahl des Modells ändert den Median des Vielfachen bei „zwei Kapazitäten“ gegenüber der Schwelle wenig, im einzelnen Profil aber bis weit darunter; die vorgegebene Annahme „höchstens 15 Minuten“ senkt den Median deutlich (Experiment 2). | – |
| **Ein Vielfaches ist eine Funktion von Überlast, Modell und Generator** | Über alle Profile ein Median, bei kleiner Überlast ein viel größeres Vielfaches, bei großer ein kleineres; die Mediane zweier Zufalls-Seed-Sätze liegen bei kleiner Überlast (nur wenige Profile) weit auseinander, sonst dicht beieinander (Experiment 2). | – |
| **Dreiecks-Fundamentaldiagramm** | Mit Greenshields gilt die Handformel nicht: freie Fahrt ist bei hoher Dichte langsamer als $v_f$, die Verlangsamung steht dann in der Verzögerung. | zelltransmission-demo (zwei Diagramme) |
| **Die Handformel gilt für eine Punktwarteschlange** | Bei Zellen von 0,278 km weicht das CTM bei kleinen Warteschlangen ab (die Paare über 3 % Abweichung, Kernfrage 1); bei einer Spitze, die im Messhorizont nicht abgebaut ist, gilt das Vielfache der Formel nicht. | – |
| **Abfahrt ohne eigene Kapazitätsgrenze** | Der Rückstau-Reiter ist eine Konstruktion; eine Abfahrt mit Kapazitätsgrenze ist nicht gemessen. | – |
| **Mikro gegen Makro nur an zwei Zellen mit Rückstau** | Die zwei Zellen mit Wunschgeschwindigkeit haben fast keinen Rückstau; der Abfall des Mikromodells hängt am Parametersatz. IDM-Parameter und Stabilität führt stringstabilitaet-demo. | stringstabilitaet-demo |
| **Eine Dichte je Spur, kein Spurwechsel, kein Fahrerverhalten** | Spurwahl, Spurwechsel am Engpass und die Ursache des Abfalls sind nicht modelliert. | – |
| **Wirkung des Abfalls auf die Steuerung** | Was ein Abfall für die Wirksamkeit einer Zuflussregelung bedeutet, ist hier nicht untersucht. | auffahrt-dosierung-demo |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/kapazitaetsabfall-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind ein Nachfrageprofil $\lambda(t)$ (Fz/h) an einem Engpass der Kapazität $Q_B$ und ein Kapazitätsabfall $\delta$; gesucht ist die Verzögerung $V$ (Fz·h), einmal als Fläche im Warteschlangendiagramm, einmal im CTM.

| Symbol | Bedeutung |
|---|---|
| $\lambda(t)$ | Nachfrage (Fahrzeuge je Stunde), $\lambda_0$ Grundlast, $\lambda_1$ Spitze, $T$ Dauer der Spitze |
| $Q_B$, $\mu$ | Kapazität des Engpasses (5000 Fz/h) und Abfluss bei Warteschlange $\mu = (1 - \delta)\,Q_B$ |
| $\delta$, $\varepsilon$, $l$ | Kapazitätsabfall, Überlast der Spitze ($\lambda_1 = (1 + \varepsilon)\,Q_B$), Grundlast ($\lambda_0 = l\,Q_B$) |
| $Q(t)$, $Q_{\max}$, $T_{ab}$, $V$ | Warteschlange (Fz), Warteschlange am Ende der Spitze, Abbauzeit, Verzögerung (Fz·h) |
| $\rho$, $q(\rho)$, $v_f$, $w$, $\rho_j$, $\rho_c$ | Dichte, Fluss, freie Geschwindigkeit, Rückwärtswelle, Staudichte, kritische Dichte (je Spur) |
| $\rho_q$, $s$ | Dichte im Rückstau, Geschwindigkeit der Rückstaufront |
| $F$, $S$, $R$, $n$, $\Delta x$, $\Delta t$ | Fluss über den Zellrand, Senden, Empfangen, Zahl der Spuren, Zellenlänge, Zeitschritt (CFL-Zahl $v_f\,\Delta t/\Delta x = 1$) |
| $\beta$, $D$ | Anteil der Abfahrer, Stauraum in Zellen |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/kapazitaetsabfall-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Gegeben und gesucht.** Gegeben sind ein Nachfrageprofil $\lambda(t)$ (Fz/h) an einem Engpass der Kapazität $Q_B$ und ein Kapazitätsabfall $\delta$; gesucht ist die Verzögerung
$V$ (Fz·h), einmal als Fläche im Warteschlangendiagramm, einmal im CTM.

| Symbol | Bedeutung |
|---|---|
| $\lambda(t)$ | Nachfrage (Fahrzeuge je Stunde), $\lambda_0$ Grundlast, $\lambda_1$ Spitze, $T$ Dauer der Spitze (nur in der Rechteckspitze; in der IDM-Formel unten ist $T$ die Zeitlücke, eine andere Größe) |
| $Q_{\max}$, $T_{ab}$ | Warteschlange am Ende der Spitze (Fz), Abbauzeit danach (h) |
| $Q_B$, $\mu$ | Kapazität des Engpasses (5000 Fz/h) und Abfluss bei Warteschlange $\mu = (1 - \delta)\,Q_B$ |
| $\delta$, $\varepsilon$, $l$ | Kapazitätsabfall, Überlast der Spitze ($\lambda_1 = (1 + \varepsilon)\,Q_B$), Grundlast ($\lambda_0 = l\,Q_B$) |
| $Q(t)$, $V$ | Warteschlange (Fz), Verzögerung (Fz·h) |
| $\rho$, $q(\rho)$, $v_f$, $w$, $\rho_j$ | Dichte, Fluss, freie Geschwindigkeit, Rückwärtswelle, Staudichte (je Spur) |
| $\rho_q$, $s$ | Dichte im Rückstau, Geschwindigkeit der Rückstaufront (in der IDM-Formel ist $s$ der Abstand zum Vordermann, siehe unten) |
| $\rho_c$, $n$ | kritische Dichte je Spur (25 Fz/km), Zahl der Spuren einer Zelle |
| $F$, $S$, $R$, $\Delta x$, $\Delta t$ | Fluss über den Zellrand, Senden, Empfangen, Zellenlänge, Zeitschritt (CFL-Zahl $v_f\,\Delta t/\Delta x = 1$) |
| $\beta$, $D$ | Anteil der Abfahrer, Stauraum in Zellen |
| $v$, $v_0$, $\Delta v$ | IDM: Geschwindigkeit, Wunschgeschwindigkeit, Annäherungsgeschwindigkeit an den Vordermann |
| $s$, $s^{*}$, $s_e(v)$, $s_0$ | IDM: Abstand zum Vordermann, Wunschabstand, Gleichgewichtsabstand, Mindestabstand |
| $T$, $a$, $b$ | IDM: Zeitlücke (nicht die Dauer der Spitze), größte Beschleunigung, komfortable Verzögerung |

**Warteschlangendiagramm.** Die Warteschlange ändert sich mit Zufluss minus Abfluss; der Abfluss ist bei bestehender oder entstehender Warteschlange $\mu$, sonst $\min(\lambda, Q_B)$:

$$Q(t_2) = Q(t_1) + \int_{t_1}^{t_2} \bigl(\lambda(t) - \mu\bigr)\,dt, \qquad V = \int Q(t)\,dt$$

**Rechteckspitze** (Grundlast $\lambda_0$, Spitze $\lambda_1 > \mu$ über die Dauer $T$, Grundlast bis zum Abbau): die Warteschlange am Ende der Spitze, die Abbauzeit und die Fläche sind

$$Q_{\max} = (\lambda_1 - \mu)\,T, \qquad T_{ab} = \frac{Q_{\max}}{\mu - \lambda_0}, \qquad V = \tfrac{1}{2}\,Q_{\max}\,(T + T_{ab}) = \frac{T^{2}\,(\lambda_1 - \mu)(\lambda_1 - \lambda_0)}{2\,(\mu - \lambda_0)}.$$

**Vielfaches des Abfalls.** Das Verhältnis zur Verzögerung ohne Abfall ($\mu = Q_B$) ist unabhängig von $T$:

$$\frac{V(\delta)}{V(0)} = \frac{\varepsilon + \delta}{\varepsilon}\cdot\frac{1 - l}{1 - l - \delta}.$$

**Rückstaufront** (Rankine-Hugoniot). Im Rückstau auf 3 Spuren gilt $q = w\,(3\rho_j - \rho)$, also $\rho_q = 3\rho_j - \mu/w$; der freie Zustand mit Zufluss $\lambda_1$ hat die Dichte $\lambda_1/v_f$:

$$s = \frac{\mu - \lambda_1}{\rho_q - \lambda_1 / v_f}.$$

**CTM mit Engpass.** Je Zellrand der Fluss $F = \min(S, R)$ mit $S(\rho) = n\,q(\min(\rho/n, \rho_c))$ und $R(\rho) = n\,q(\max(\rho/n, \rho_c))$ (n Spuren); in der Engpasszelle wird bei Abfall $S$ und $R$ auf $(1 - \delta)\,Q_B$ gekappt:

$$\rho_i^{k+1} = \rho_i^{k} - \frac{\Delta t}{\Delta x}\,\bigl(F_{i+1/2} - F_{i-1/2}\bigr).$$

**Abfallmodelle** (Annahmen). Schwelle: Abfall an, wenn $S$ der Vorzelle $> Q_B$. Zwei Kapazitäten: an, solange die Vorzelle gestaut ist ($\rho > \rho_c$ je Spur). Zeitbegrenzt: wie zwei Kapazitäten, aber höchstens 15 Minuten je Rückstau.
Hysterese (nur im Test und in den Messreihen, nicht in der Auswahl der App): an bei $S > Q_B$, aus erst bei $S \le (1 - \delta)\,Q_B$.

**Abzweig (FIFO).** An der Abfahrt fährt der Anteil $\beta$ ab; der Gesamtfluss ist durch das Empfangen der Folgezelle begrenzt, durch das $(1 - \beta)$ der Fahrzeuge weiterfährt:

$$F = \min\Bigl(S_{j-1},\; \frac{R_j}{1 - \beta}\Bigr).$$

**Mikro: IDM.** Beschleunigung mit Wunschabstand $s^{*}$ und Gleichgewichtsabstand $s_e(v)$:

$$\dot v = a\Bigl(1 - \bigl(\tfrac{v}{v_0}\bigr)^{4} - \bigl(\tfrac{s^{*}}{s}\bigr)^{2}\Bigr), \quad s^{*} = s_0 + vT + \frac{v\,\Delta v}{2\sqrt{a\,b}}, \quad s_e(v) = \frac{s_0 + vT}{\sqrt{1 - (v/v_0)^{4}}}.$$

**Literatur.** Kapazitätsabfall: Spannen je Stelle etwa 3 bis 18 % (Han u. a., arXiv 2602.22019, Einleitung, nur Teile über eine automatische Zusammenfassung gelesen, mit Verweis u. a. auf Cassidy und Bertini 1999, Srivastava und Geroliminis 2013); an einer Stelle zeitlich schwankend: Chung u. a. 2007 (ebenda zitiert; Cassidy und Bertini und Chung nur dort bekannt);
Zwei-Kapazitäten-Modell: Srivastava und Geroliminis 2013, Transportation Research Part C 30, 161–177 (nur Kurzfassung gelesen; die Demo bildet die Idee nach, nicht das Verfahren). Das Modell „höchstens 15 Minuten“ und der Name „Hysterese“ sind Eigenwahl.
IDM: Treiber, Hennecke und Helbing 2000, Physical Review E 62, 1805 (Tabelle I, nur Teile über eine automatische Zusammenfassung gelesen, nicht im Volltext). Alle Literaturangaben vor Veröffentlichung am Original prüfen; Lesestufen je Quelle in der README.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
