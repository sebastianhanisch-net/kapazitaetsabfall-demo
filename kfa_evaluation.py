"""Auswertung: Analysen der Experimente und ihre Verdikte als reine Funktionen `verdict_*(...) -> (Art, Text)` (Art = Name einer st-Funktion).

Jede Zahl im Verdikttext wird aus der Rechnung gebildet (f-String), keine steht fest im Text. Einheiten: km, h, Fz/h, Fz·h (Fahrzeugstunden); Zeitschritt Δt = 10 s.
Die Kennzahlen aus den eingefrorenen Reihen stehen in `kfa_messreihen.py`."""

import time
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

import kfa_constants as C
import kfa_engpass as E
import kfa_messreihen as M
import kfa_rng as R

DX_KM = M.DX_KM


def dez(x, stellen=2):
    """Zahl mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def sig(x, stellen=3):
    """Zahl in Kurzschreibweise mit Dezimalkomma (g-Format)."""
    return f"{x:.{stellen}g}".replace(".", ",")


def prozent(x, stellen=1):
    """Anteil als Prozentzahl mit Dezimalkomma und geschütztem Leerzeichen vor dem Zeichen."""
    return f"{100.0 * x:.{stellen}f}".replace(".", ",") + " %"


def tsd(n):
    """Ganzzahl mit Leerzeichen als Tausendertrennung (25 600)."""
    return f"{int(round(n)):,}".replace(",", " ")


def vz(x, stellen=1):
    """Vorzeichenbehaftete Prozentzahl (Abweichung) mit Dezimalkomma."""
    return f"{100.0 * x:+.{stellen}f}".replace(".", ",") + " %"


# ------------------------------------------------------------------ Experiment 1: Warteschlangendiagramm gegen CTM
@dataclass(frozen=True)
class Settings:
    """Die Regler der Seitenleiste (Rechteckprofil: Grundlast, Spitze, Dauer, Abfall), ganze Prozent und Minuten."""

    grundlast: int = C.DEFAULT_GRUNDLAST
    eps: int = C.DEFAULT_EPS
    dauer: int = C.DEFAULT_DAUER
    delta: int = C.DEFAULT_DELTA

    @property
    def l(self) -> float:
        return round(self.grundlast / 100.0, 9)

    @property
    def e(self) -> float:
        return round(self.eps / 100.0, 9)

    @property
    def d(self) -> float:
        return round(self.delta / 100.0, 9)

    @property
    def dauer_h(self) -> float:
        return self.dauer / 60.0


def profil_von(s: Settings) -> np.ndarray:
    return E.rechteck_profil_qb(s.l, s.e, s.dauer_h, s.d, E.q_engpass(), C.START_H)


@dataclass
class Analyse:
    s: Settings
    lam: np.ndarray
    qb: float
    mu: float
    ueberlast: bool
    ctm0: E.EngpassLauf
    ctm: E.EngpassLauf
    hand0: E.HandLauf
    hand: E.HandLauf
    abweichung: float            # (CTM − Hand) / Hand, nan ohne Hand-Verzögerung
    vielfaches_ctm: float        # nan ohne Abfall oder ohne Überlast
    vielfaches_hand: float
    vielfaches_formel: float
    front_spitze: float          # km/h, nan ohne Überlast
    front_danach: float
    rueckstau_ende_spitze_km: float
    warteschlange_ende_spitze: float
    abbau_h: float


def analyse(s: Settings) -> Analyse:
    qb = E.q_engpass()
    lam = profil_von(s)
    mu = (1.0 - s.d) * qb
    ueberlast = s.e > 0
    ctm0 = E.lauf_engpass(lam, 0.0)
    ctm = E.lauf_engpass(lam, s.d, aufzeichnen=6)          # alle 6 Schritte (1 min) ein Schnappschuss der Dichten für das Orts-Zeit-Bild
    hand0 = E.hand_lauf(lam, qb, 0.0)
    hand = E.hand_lauf(lam, qb, s.d, aufzeichnen=True)
    nan = float("nan")
    ab = (ctm.verzoegerung - hand.flaeche) / hand.flaeche if hand.flaeche > 0 else nan
    viel_c = ctm.verzoegerung / ctm0.verzoegerung if (s.delta > 0 and ctm0.verzoegerung > 1e-9) else nan
    viel_h = hand.flaeche / hand0.flaeche if (s.delta > 0 and hand0.flaeche > 1e-9) else nan
    viel_f = E.vielfaches_formel(s.e, s.d, s.l) if (s.delta > 0 and ueberlast) else nan
    if ueberlast:
        q1, l0 = (1.0 + s.e) * qb, s.l * qb
        front = E.frontgeschwindigkeit(mu, q1)
        danach = E.frontgeschwindigkeit(mu, l0)
        stau = E.warteschlange_nach_spitze(q1, s.dauer_h, mu)
        laenge = abs(front) * s.dauer_h
        abbau = E.abbauzeit(l0, mu, stau)
    else:
        front = danach = laenge = stau = abbau = nan
    return Analyse(s, lam, qb, mu, ueberlast, ctm0, ctm, hand0, hand, ab, viel_c, viel_h, viel_f, front, danach, laenge, stau, abbau)


def verdict_engpass(a: Analyse):
    """Verdikt von Experiment 1: CTM gegen Handrechnung und, mit Abfall, das Vielfache gegen ohne Abfall."""
    s = a.s
    spitze = (1.0 + s.e) * a.qb
    if not a.ueberlast or a.hand.flaeche <= 1e-9:
        return "info", (f"Die Spitze von {tsd(spitze)} Fz/h liegt unter Q_B = {tsd(a.qb)} Fz/h: Es entsteht keine Warteschlange, die Verzögerung ist 0 "
                        f"(CTM {dez(a.ctm.verzoegerung, 2)} Fz·h, Hand {dez(a.hand.flaeche, 2)} Fz·h). Der Abfall wirkt nicht, weil er erst bei einer Warteschlange einsetzt.")
    text = (f"CTM {dez(a.ctm.verzoegerung, 2)} Fz·h gegen Hand {dez(a.hand.flaeche, 2)} Fz·h ({vz(a.abweichung, 2)}); Zellenlänge {dez(DX_KM, 2)} km.")
    if s.delta > 0:
        text += (f" Gegen ohne Abfall ist die Verzögerung im CTM das {dez(a.vielfaches_ctm, 2)}-fache, in der Handrechnung das {dez(a.vielfaches_hand, 2)}-fache; "
                 f"die Formel (Rechteck, Grundlast bis zum Abbau) gibt das {dez(a.vielfaches_formel, 2)}-fache.")
    return "success", text


# ------------------------------------------------------------------ Experiment 2: wie oft so viel
def formel_tabelle(grundlast_pct: int):
    """Vielfaches nach der Formel (ε + δ) / ε · (1 − l) / (1 − l − δ): Zeilen ε, Spalten δ, bei der Grundlast l (Anteil von Q_B)."""
    l = grundlast_pct / 100.0
    return [{"eps": e, "werte": [E.vielfaches_formel(e / 100.0, d / 100.0, l) for d in C.DELTAS_TABELLE]} for e in C.FORMEL_EPS]


def vielfaches_gefroren(delta_pct: int, bereich: str):
    """Median des Vielfachen mit Standardfehler in beiden Profilsätzen (A, B) für einen Bereich der Überlast ε."""
    d = delta_pct / 100.0
    return {n: M.vielfaches_zeile(n, d, bereich) for n in ("a", "b")}


def verdict_vielfaches(delta_pct: int, bereich_name: str, zeilen: dict):
    a, b = zeilen["a"], zeilen["b"]
    return "info", (f"{bereich_name}, Abfall {delta_pct} %: Die Verzögerung wird im Median das {dez(a['median'], 2)}-fache (Standardfehler {dez(a['se'], 2)}, {a['n']} überlastete Profile, "
                    f"Zufalls-Seed-Satz A) bzw. das {dez(b['median'], 2)}-fache ({dez(b['se'], 2)}, {b['n']} Profile, Satz B). "
                    f"Der Unterschied zwischen den Sätzen ist {dez(abs(a['median'] - b['median']), 2)}: Eine Schlagzeile braucht die Streuung.")


def verdict_modelle(delta_pct: int):
    """Wie weit senkt die Annahme „Abfall höchstens 15 min“ den Median des Vielfachen (gegen die Schwelle)?"""
    d = delta_pct / 100.0
    s, z, t = M.modell_zeile("schwelle", d), M.modell_zeile("zwei", d), M.modell_zeile("zeitbegrenzt", d)
    pz, pt = M.modell_paar("zwei", d), M.modell_paar("zeitbegrenzt", d)
    return "info", (f"Bei Abfall {delta_pct} % und {s['n']} überlasteten Profilen: Schwelle Median das {dez(s['median'], 2)}-fache; Zwei Kapazitäten das {dez(z['median'], 2)}-fache "
                    f"(im Paar mit der Schwelle im Median {dez(pz['median'], 3)}, kleinstes Verhältnis {dez(pz['min'], 2)}); die Annahme „höchstens 15 min“ senkt den Median auf "
                    f"das {dez(t['median'], 2)}-fache (Paarverhältnis {dez(pt['median'], 3)}, kleinstes {dez(pt['min'], 2)}).")


def live_vielfaches(seed: int, modus: str, n: int = C.LIVE_PROFILE):
    """12 Profile aus dem Zufalls-Seed, je ein Lauf ohne Abfall und mit 5, 10, 15 % im gewählten Abfallmodell. Rückgabe: Mediane, Zahl überlasteter Profile, Rechenzeit."""
    t0 = time.time()
    rng = R.SplitMix64(seed)
    qb = E.q_engpass()
    profs = [E.profil(rng, qb) for _ in range(n)]
    ohne = np.array([E.lauf_engpass(lam, 0.0).verzoegerung for lam, _ in profs])
    ueber = ohne >= 1.0
    zeilen = {}
    for d in C.DELTAS_TABELLE:
        mit = np.array([E.lauf_engpass(lam, d / 100.0, modus).verzoegerung for lam, _ in profs])
        v = mit[ueber] / ohne[ueber]
        zeilen[d] = {"median": float(np.median(v)) if len(v) else float("nan"), "min": float(v.min()) if len(v) else float("nan"), "max": float(v.max()) if len(v) else float("nan")}
    return {"profile": n, "ueberlastet": int(ueber.sum()), "zeilen": zeilen, "sekunden": time.time() - t0}


def verdict_live(r: dict, seed: int, modus: str):
    if r["ueberlastet"] == 0:
        return "warning", (f"Von {r['profile']} Profilen (Zufalls-Seed {seed}) ist keines überlastet: Es gibt kein Vielfaches. Einen anderen Zufalls-Seed wählen.")
    teile = ", ".join(f"{d} %: {dez(z['median'], 2)}" for d, z in r["zeilen"].items())
    return "info", (f"{r['ueberlastet']} von {r['profile']} Profilen (Zufalls-Seed {seed}) sind überlastet; Median des Vielfachen im Modell „{modus}“ bei Abfall {teile}. "
                    f"Mit so wenigen Profilen streut der Median stark (Rechenzeit {dez(r['sekunden'], 1)} s).")


def kleine_warteschlangen():
    """Beispiel kleiner Warteschlangen (30 s Spitze mit 5100 Fz/h, danach 2 h mit 4700 Fz/h, Abfall 10 %): Hand und die drei Abfallmodelle."""
    qb = E.q_engpass()
    lam = np.concatenate([np.full(180, 3000.0), np.full(3, 5100.0), np.full(720, 4700.0)])
    zeilen = {"hand": E.hand_lauf(lam, qb, 0.10).flaeche}
    for m in ("schwelle", "zwei", "zeitbegrenzt"):
        zeilen[m] = E.lauf_engpass(lam, 0.10, m).verzoegerung
    zeilen["warteschlange_ende"] = E.hand_lauf(lam, qb, 0.10).warteschlange_ende
    return zeilen


def verdict_kleine_warteschlangen(z: dict):
    return "warning", (f"Nach 30 min Grundlast mit 3000 Fz/h eine Spitze von nur 30 s mit 5100 Fz/h, danach 2 h mit 4700 Fz/h, dann endet die Nachfrage (Abfall 10 %): Handrechnung {dez(z['hand'], 1)} Fz·h (die Warteschlange wächst auf "
                       f"{dez(z['warteschlange_ende'], 0)} Fz, weil der Abfluss unter dem Zufluss bleibt, solange sie besteht); Schwelle {dez(z['schwelle'], 1)} Fz·h; "
                       f"Zwei Kapazitäten {dez(z['zwei'], 1)} Fz·h, weil der Abfall dort erst bei gestauter Vorzelle greift und die Warteschlange von 5 Fz sich sofort auflöst; "
                       f"zeitbegrenzt {dez(z['zeitbegrenzt'], 1)} Fz·h.")


# ------------------------------------------------------------------ Experiment 3: Rückstau auf die Zufahrt
@dataclass
class RueckstauAnalyse:
    s: Settings
    beta: float
    zeilen: dict                  # D -> EngpassLauf
    hand_nutzer: float
    hand_nutzer_warteschlange: float
    hand_gesamt: float


def analyse_rueckstau(s: Settings, beta_pct: int) -> RueckstauAnalyse:
    qb = E.q_engpass()
    lam = profil_von(s)
    beta = beta_pct / 100.0
    hn = E.hand_lauf((1.0 - beta) * lam, qb, s.d)
    zeilen = {D: E.lauf_engpass(lam, s.d, abzweig=E.B0 - D, beta=beta) for D in C.STAURAUM_ZELLEN}
    return RueckstauAnalyse(s, beta, zeilen, hn.flaeche, hn.warteschlange_max, E.hand_lauf(lam, qb, s.d).flaeche)


def verdict_rueckstau(a: RueckstauAnalyse, D: int):
    z = a.zeilen[D]
    nutzer_alle = [r.d_engpass_nutzer for r in a.zeilen.values()]
    gleich = max(nutzer_alle) - min(nutzer_alle) <= 1e-6 * max(1.0, max(nutzer_alle))
    km = D * DX_KM
    if a.hand_nutzer <= 1e-9:
        return "info", "Bei dieser Nachfrage entsteht keine Warteschlange: kein Rückstau, keine Verzögerung für Engpass-Nutzer oder Abfahrer."
    kopf = (f"Im FIFO-Modell {'hängt' if gleich else 'hing'} die Verzögerung der Engpass-Nutzer {'nicht ' if gleich else ''}vom Stauraum ab "
            f"({dez(z.d_engpass_nutzer, 2)} Fz·h bei D = {D} Zellen; Handrechnung mit (1 − β) λ: {dez(a.hand_nutzer, 2)} Fz·h). ")
    if z.ueberlauf_schritte > 0:
        t_min = z.erste_ueberlauf_schritt * E.DT_S / 60.0 - C.START_H * 60.0
        p = z.d_abfahrer / z.d_engpass_nutzer if z.d_engpass_nutzer > 0 else float("nan")
        return "warning", kopf + (f"Der Rückstau erreicht die Abfahrt {dez(t_min, 0)} min nach Beginn der Spitze und bleibt {dez(z.ueberlauf_schritte * E.DT_S / 60.0, 0)} min dort; "
                                  f"die Abfahrer verlieren {dez(z.d_abfahrer, 2)} Fz·h ({prozent(p)} der Verzögerung der Engpass-Nutzer).")
    return "success", kopf + (f"Bei {dez(km, 2)} km Stauraum erreicht der Rückstau die Abfahrt nicht (längster Rückstau {dez(z.rueckstau_km, 2)} km): Die Abfahrer verlieren nichts.")


def rechenfehler_beispiel(a: RueckstauAnalyse, D: int) -> dict:
    """Die Handformel mit der Gesamtnachfrage statt der der Engpass-Nutzer gegen die gemessene Gesamtverzögerung im CTM."""
    z = a.zeilen[D]
    return {"hand_gesamt": a.hand_gesamt, "ctm_gesamt": z.verzoegerung, "faktor": a.hand_gesamt / z.verzoegerung if z.verzoegerung > 0 else float("nan")}


# ------------------------------------------------------------------ Absatz Mikro gegen Makro (eingefroren)
SATZ_NAMEN = {"vergleich": "Vergleichssatz (T 1,5 s, a 1,4, b 2,0)", "original": "Tabelle I des Originalaufsatzes (T 1,6 s, a 0,73, b 1,67)"}
ART_NAMEN = {"zeitluecke": "Engpass durch Zeitlücke", "wunschgeschwindigkeit": "Engpass durch Wunschgeschwindigkeit"}
ZEILEN_NAMEN = {"ohne": "CTM ohne Abfall", "abfluss": "CTM mit Abfall aus dem Abfluss", "verzoegerung": "CTM mit auf die Verzögerung kalibriertem Abfall"}


def mikro_tabelle():
    """Zeilen der Tabelle „Mikro gegen Makro“ (jede Zelle: Parametersatz × Engpassart × Abfall)."""
    zeilen = []
    for satz in ("vergleich", "original"):
        for art in ("zeitluecke", "wunschgeschwindigkeit"):
            for z in M.mikro_zeilen(satz, art):
                zeilen.append({"satz": satz, "art": art, **z})
    return zeilen


def verdict_mikro():
    ab_v = M.mikro_abfall_abfluss("vergleich", "zeitluecke")
    ab_o = M.mikro_abfall_abfluss("original", "zeitluecke")
    zo = {z["name"]: z for z in M.mikro_zeilen("original", "zeitluecke")}
    return "info", (f"Aus dem Abfluss des Mikromodells gemessen liegt der Abfall im Mittel bei {prozent(ab_v['mittel'])} (Vergleichssatz, {ab_v['auswertbar']} von {ab_v['profile']} Kalibrierprofilen auswertbar: "
                    f"Rückstau von mindestens 0,6 km über eine Zeitspanne von mindestens 5 Minuten) "
                    f"und {prozent(ab_o['mittel'])} (Tabelle I des Originalaufsatzes, {ab_o['auswertbar']} von {ab_o['profile']}). Das CTM mit dem Wert aus dem Abfluss liegt beim Original-Satz "
                    f"{vz(zo['abfluss']['median'])} über dem Mikromodell (ohne Abfall {vz(zo['ohne']['median'])}); mit dem auf die Verzögerung kalibrierten δ = {dez(zo['verzoegerung']['delta'], 2)} "
                    f"im Median {vz(zo['verzoegerung']['median'])} (Betrag bis {prozent(zo['verzoegerung']['betrag_max'])}).")


# ------------------------------------------------------------------ Kernfragen (aus den eingefrorenen Reihen)
def kernfragen():
    """Drei Kernfragen mit ihrer Antwort aus den eingefrorenen Reihen: [(Frage, Antwort)]."""
    pa, pb = M.paare_ueber("a", 1.0), M.paare_ueber("b", 1.0)
    r0, r15 = M.abweichung_zeile("a", 0.0, 1.0), M.abweichung_zeile("a", 0.15, 1.0)
    aus = M.ausreisser_klein()
    alle, kl, gr = M.vielfaches_zeile("a", 0.05), M.vielfaches_zeile("a", 0.05, "klein"), M.vielfaches_zeile("a", 0.05, "gross")
    r5 = M.rueckstau_zeile(5)
    rs = M.rueckstau()
    return [
        ("Wie genau ist die Handrechnung am Warteschlangendiagramm gegenüber dem CTM?",
         f"Im Median weicht das CTM um {vz(r0['median'], 3)} (Abfall 0) bis {vz(r15['median'], 2)} (Abfall 15 %) von der Handrechnung ab (Profilsatz A). "
         f"In {pa['ueber']} von {pa['paare']} Paaren (Satz B: {pb['ueber']} von {pb['paare']}) sind es über 3 %; der größte Betrag ist {prozent(pa['betrag_max'])} in Satz A und {prozent(pb['betrag_max'])} in Satz B "
         f"(ein Paar ist ein Profil bei einem Abfall von 0, 5, 10 oder 15 % mit Hand-Fläche von mindestens 1 Fz·h). "
         f"Alle {aus['paare']} Paare beider Sätze haben eine größte Hand-Warteschlange von höchstens {dez(aus['queue_max'], 0)} Fz."),
        ("Um das Wievielfache steigt die Verzögerung durch den Abfall?",
         f"Das hängt an Überlast und Modell: bei Abfall 5 % (Profilsatz A, CTM, Modell Schwelle) ist die Verzögerung im Median das {dez(alle['median'], 2)}-fache über alle überlasteten Profile, "
         f"bei ε ≤ 0,10 das {dez(kl['median'], 1)}-fache und bei ε > 0,25 das {dez(gr['median'], 1)}-fache (jeweils derselbe Abfall von 5 % und derselbe Profilsatz)."),
        ("Was kostet ein Rückstau auf der Zufahrt?",
         f"Im FIFO-Modell nichts bei den Engpass-Nutzern (das ergibt sich aus der Bauweise des Abzweigs, ist nicht gemessen), aber bei kurzem Stauraum den Abfahrern: bei {r5['D']} Zellen ({dez(r5['km'], 2)} km; Anteil der Abfahrer {prozent(rs['beta'], 0)}, Abfall {prozent(rs['delta'], 0)}, Modell Schwelle) erreicht der Rückstau die Abfahrt in {r5['mit_rueckstau']} von {r5['profile']} Profilen; "
         f"die Abfahrer verlieren zusammen {dez(r5['abfahrer'], 0)} Fz·h gegen {dez(r5['nutzer'], 0)} Fz·h der Engpass-Nutzer."),
    ]


# ------------------------------------------------------------------ Texte und Tabellen aus den eingefrorenen Reihen
def falle_schlagzeile() -> str:
    """Die benannte Falle: ein einzelnes Vielfaches ohne Überlast und Modell."""
    z = {(n, b): M.vielfaches_zeile(n, 0.05, b) for n in ("a", "b") for b in ("alle", "klein", "gross")}
    return (f"Benannte Falle: „5 % Abfall machen die Verzögerung zum {dez(z['a', 'alle']['median'], 2)}-fachen“ ist nur ein Median über alle überlasteten Profile "
            f"(Satz A {dez(z['a', 'alle']['median'], 2)}, Satz B {dez(z['b', 'alle']['median'], 2)}). Bei einer Überlast ε ≤ 0,10 ist es das {dez(z['a', 'klein']['median'], 1)}-fache (Satz A) "
            f"bzw. {dez(z['b', 'klein']['median'], 1)}-fache (Satz B), bei ε > 0,25 das {dez(z['a', 'gross']['median'], 1)}- bzw. {dez(z['b', 'gross']['median'], 1)}-fache. "
            "Ohne Überlast, Modell und Generator ist die Zahl nicht zu gebrauchen. Gegenfall: Liegt die Nachfrage unter Q_B, ist das Vielfache nicht definiert (Verzögerung 0).")


def hysterese_satz() -> str:
    gleich = [M.modell_gleiche_verzoegerung("hysterese", d / 100.0) for d in C.DELTAS_TABELLE]
    n = M.modell_zeile("schwelle", 0.05)["n"]
    return f"in der Messreihe auf 0,1 % dieselbe Verzögerung wie die Schwelle in {gleich[0]}, {gleich[1]} und {gleich[2]} von {n} Profilen (Abfall 5, 10, 15 %)"


def horizont_tabelle():
    """Vielfaches im CTM gegen die Formel, Rechteckspitze ε = 0,40, Grundlast 0,6 Q_B, Abfall 10 %, Modell Schwelle: Nachfrage endet 1 h nach der Spitze (kurz) gegen Grundlast bis zum Abbau (lang)."""
    zeilen = []
    for t in (15, 30, 60, 120):
        f = M.rechteck_fall(0.40, t)["delta"]["0.1"]
        zeilen.append((t, f["formel"], f["kurz"]["schwelle"], f["lang"]["schwelle"]))
    rueck = [rueckstau_rechteck(t) for t, *_ in zeilen]
    return {"Dauer der Spitze (min)": [str(t) for t, *_ in zeilen], "Formel": [f"{dez(f, 3)}-fach" for _, f, _, _ in zeilen],
            "CTM, Nachfrage endet 1 h nach der Spitze": [f"{dez(k, 3)}-fach" for _, _, k, _ in zeilen], "CTM, Grundlast bis zum Abbau": [f"{dez(l, 3)}-fach" for _, _, _, l in zeilen],
            f"Längster Rückstau im CTM (Zellen vor dem Engpass, höchstens {E.B0})": [f"{r['zellen']} ({dez(r['km'], 1)} km)" for r in rueck]}


@lru_cache(maxsize=None)
def rueckstau_rechteck(dauer_min: int, eps: float = 0.40, grundlast: float = 0.6, delta: float = 0.10) -> dict:
    """Längster zusammenhängender Rückstau vor dem Engpass (Zellen mit Dichte je Spur über ρ_c) und größte Warteschlange am Zugang im CTM, Modell Schwelle, Rechteckspitze
    mit Grundlast bis zum Abbau (gleiches Profil wie die Spalte „Grundlast bis zum Abbau“ von `horizont_tabelle`). Ein CTM-Lauf, Rechenzeit unter einer Sekunde."""
    qb = E.q_engpass()
    lam = E.rechteck_profil_qb(grundlast, eps, dauer_min / 60.0, delta, qb, C.START_H)
    r = E.lauf_engpass(lam, delta, "schwelle")
    return {"zellen": r.rueckstau_max_zellen, "km": r.rueckstau_km, "zugang_max": r.zugang_max}


def rueckstau_tabelle():
    zeilen = [M.rueckstau_zeile(D) for D in M.STAURAEUME]
    vorher = [M.rueckstau_vorhersage(D) for D in M.STAURAEUME]
    return {
        "Stauraum D (Zellen)": [str(z["D"]) for z in zeilen], "Länge (km)": [dez(z["km"], 2) for z in zeilen],
        "Profile mit Rückstau über die Abfahrt (von 120)": [str(z["mit_rueckstau"]) for z in zeilen],
        "mittlere Dauer dort (min)": [dez(z["dauer_min"], 1) for z in zeilen],
        "Verzögerung der Abfahrer (Fz·h)": [dez(z["abfahrer"], 0) for z in zeilen], "Verzögerung der Engpass-Nutzer (Fz·h)": [dez(z["nutzer"], 0) for z in zeilen],
        "Abfahrer / Engpass-Nutzer": [dez(z["verhaeltnis"], 3) for z in zeilen],
        "Vorhersage Hand: beide ja / nur Vorhersage / nur CTM / beide nein": [f"{v['beide_ja']} / {v['nur_vorhersage']} / {v['nur_ctm']} / {v['beide_nein']}" for v in vorher],
    }


def mikro_dataframe():
    zeilen = mikro_tabelle()
    return {
        "Parametersatz": [SATZ_NAMEN[z["satz"]] for z in zeilen], "Engpassart": [ART_NAMEN[z["art"]] for z in zeilen], "Variante": [ZEILEN_NAMEN[z["name"]] for z in zeilen],
        "δ": [dez(z["delta"], 3) for z in zeilen], "Rückstau ≥ 0,6 km (von 20 Bewertungsprofilen)": [str(z["mit_rueckstau"]) for z in zeilen],
        "(CTM − Mikro) / Mikro, Median": [vz(z["median"]) for z in zeilen], "10 %- bis 90 %-Quantil": [f"{vz(z['q10'])} bis {vz(z['q90'])}" for z in zeilen],
        "Betrag max": [prozent(z["betrag_max"]) for z in zeilen], "Rangkorrelation": [dez(z["rang"], 3) for z in zeilen],
    }
