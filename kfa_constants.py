"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets.

Rechenbudget (DEMO-PLAYBOOK §1c): Standardansicht in wenigen Sekunden. Ein CTM-Lauf (72 Zellen, bis zu 5 h in Schritten zu 10 s) braucht rund 20 ms,
Experiment 1 rechnet zwei Läufe (mit und ohne Abfall) plus die Handrechnung. Experiment 2 live: 12 Profile mal (1 + 3) Läufe, hinter einem Knopf; Experiment 3 live:
5 Läufe zu den 5 Stauräumen. Alles Größere (240 Profile, Abfallmodelle, Mikro gegen Makro) ist eingefroren (`data/`, Erzeuger `tools/kfa_make_tables.py`)."""

# --- feste Annahmen (Einheiten km, h, Fz je Spur) --------------------------------------------------------------------------------------------
VF, W, RHO_J = 100.0, 20.0, 150.0          # Dreieck je Spur: rho_c = 25 Fz/km, Kapazität 2500 Fz/h
SPUREN_VOR, SPUREN_ENGPASS = 3, 2           # Q_B = 5000 Fz/h
N_ZELLEN, B0, DT_S = 72, 66, 10.0           # 20 km, Engpass in Zelle 66, Zellenlänge 0,278 km
STRECKE_KM = 20.0
START_H = 0.5                               # Beginn der Spitze im Rechteckprofil

# --- Seitenleiste: das Rechteckprofil von Experiment 1 (Prozentwerte als ganze Zahlen) -------------------------------------------------------
GRUNDLAST_MIN, GRUNDLAST_MAX, GRUNDLAST_STEP, DEFAULT_GRUNDLAST = 30, 70, 5, 60      # Grundlast in % von Q_B
EPS_MIN, EPS_MAX, EPS_STEP, DEFAULT_EPS = -10, 45, 5, 30                              # Spitze: (1 + eps) Q_B, eps in %
DAUER_MIN, DAUER_MAX, DAUER_STEP, DEFAULT_DAUER = 10, 120, 10, 30                     # Dauer der Spitze in Minuten
DELTA_MIN, DELTA_MAX, DELTA_STEP, DEFAULT_DELTA = 0, 15, 1, 10                        # Kapazitätsabfall in % von Q_B

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------
DELTAS_TABELLE = (5, 10, 15)                                                          # Abfall in %, wie in den eingefrorenen Reihen
EPS_BEREICHE = {
    "alle überlasteten Profile": (None, None),
    "kleine Überlast (ε ≤ 0,10)": (None, 0.10),
    "mittlere Überlast (0,10 < ε ≤ 0,25)": (0.10, 0.25),
    "große Überlast (ε > 0,25)": (0.25, None),
}
FORMEL_EPS = (5, 10, 20, 40)                                                          # ε in % für die Formeltabelle
LIVE_PROFILE = 12
DEFAULT_ZUFALLS_SEED, ZUFALLS_SEED_MAX = 4242, 999999
ABFALL_MODELLE_APP = ("schwelle", "zwei", "zeitbegrenzt")
MODELL_NAMEN = {
    "schwelle": "Schwelle (Abfall, solange die Nachfrage an den Engpass über Q_B liegt)",
    "hysterese": "Hysterese (Abfall bis die Nachfrage unter (1 − δ) Q_B fällt)",
    "zwei": "Zwei Kapazitäten (Abfall, solange die Vorzelle gestaut ist)",
    "zeitbegrenzt": "Zeitbegrenzt (Annahme: Abfall höchstens 15 Minuten je Rückstau)",
}

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------
STAURAUM_ZELLEN = (2, 5, 10, 20, 40)                                                  # Zellen zwischen Abfahrt und Engpass (0,278 km je Zelle)
DEFAULT_STAURAUM = 5
BETA_MIN, BETA_MAX, BETA_STEP, DEFAULT_BETA = 10, 40, 5, 20                           # Anteil der Abfahrer in %

COLOR_CTM = "#2F6B65"
COLOR_HAND = "#c0392b"
COLOR_OTHER = "rgba(150,150,150,0.55)"
COLOR_LINE = "#4c78a8"

DEFAULT_PRESET = "Handbeispiel: Spitze 30 min, Abfall 10 %"
PRESETS = {
    "Handbeispiel: Spitze 30 min, Abfall 10 %": {"grundlast": 60, "eps": 30, "dauer": 30, "delta": 10},
    "Ohne Abfall (δ = 0)": {"grundlast": 60, "eps": 30, "dauer": 30, "delta": 0},
    "Nachfrage unter der Kapazität": {"grundlast": 60, "eps": -5, "dauer": 30, "delta": 10},
    "Kleine Überlast (ε = 5 %)": {"grundlast": 60, "eps": 5, "dauer": 30, "delta": 10},
    "Große Überlast, lange Spitze": {"grundlast": 60, "eps": 40, "dauer": 60, "delta": 10},
    "Starker Abfall (15 %)": {"grundlast": 60, "eps": 30, "dauer": 30, "delta": 15},
}
PRESET_HELP = {
    "Handbeispiel: Spitze 30 min, Abfall 10 %": "Grundlast 3000 Fz/h, 30 Minuten lang 6500 Fz/h, Q_B = 5000 Fz/h, Abfall 10 %: die Fläche ist von Hand zu rechnen (583,33 Fz·h).",
    "Ohne Abfall (δ = 0)": "Dieselbe Spitze ohne Abfall: 328,125 Fz·h. Zum Vergleich mit dem Handbeispiel (Vielfaches 16/9 bei δ = 10 %).",
    "Nachfrage unter der Kapazität": "Die Spitze (4750 Fz/h) liegt unter Q_B: es entsteht keine Warteschlange, der Abfall wirkt nicht. Ein Preset ohne Effekt.",
    "Kleine Überlast (ε = 5 %)": "Spitze 5250 Fz/h, nur 5 % über Q_B: unter diesen sechs Presets vervielfacht der Abfall hier die Verzögerung am stärksten (Formel: Vielfaches 4).",
    "Große Überlast, lange Spitze": "Spitze 7000 Fz/h über 60 Minuten: nach der Formel ist das Vielfache des Abfalls hier nur 1,67; Warteschlange und Rückstau sind lang.",
    "Starker Abfall (15 %)": "Wie das Handbeispiel, aber der Abfluss fällt auf 4250 Fz/h: der Abfall ist eine Annahme, in der Literatur steht eine Spanne.",
}
