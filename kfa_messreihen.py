"""Auswertung der eingefrorenen Messreihen `data/kfa_*.json` (Erzeuger: `tools/kfa_make_tables.py`): reine Funktionen auf den gespeicherten Zahlen.

Jede Kennzahl der README und der App, die aus den Reihen stammt, kommt aus einer Funktion dieses Moduls (und wird in `tests/test_claims.py` an den Rohdaten nachgerechnet).
Zähleinheiten: Verzögerung in Fahrzeugstunden (Fz·h); „Paar“ = ein Profil bei einem Abfall; „überlastet“ = Verzögerung ohne Abfall mindestens 1 Fz·h."""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

import kfa_engpass as E
import kfa_rng as R
from kfa_mikro import rangkorrelation

DATA = Path(__file__).resolve().parent / "data"
DELTAS = (0.0, 0.05, 0.10, 0.15)
DELTAS_MODELLE = (0.05, 0.10, 0.15)
STAURAEUME = (40, 20, 10, 5, 2)
GRENZE_ABWEICHUNG = 0.03                 # Kriterium A2 (vorab festgelegt)
DX_KM = 100.0 * 10.0 / 3600.0            # Zellenlänge 0,278 km (v_f mal Δt)
BEREICHE = {"klein": (None, 0.10), "mittel": (0.10, 0.25), "gross": (0.25, None), "alle": (None, None)}


@lru_cache(maxsize=None)
def tabelle(name: str) -> dict:
    return json.loads((DATA / f"kfa_{name}.json").read_text(encoding="utf-8"))


def schluessel(delta: float) -> str:
    return f"{delta:g}"


def arr(x) -> np.ndarray:
    return np.array([np.nan if v is None else v for v in x], dtype=float)


# ------------------------------------------------------------------ Bootstrap (Standardfehler des Medians), plattformfest über SplitMix64
def boot_se_median(x, seed: int = 99, wiederholungen: int = 400) -> float:
    """Standardfehler des Medians per Bootstrap (400 Ziehungen mit Zurücklegen; Zufallsfolge SplitMix64 mit dem Zufalls-Seed `seed`)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 2:
        return float("nan")
    rng = R.SplitMix64(seed)
    idx = (np.array([rng.random() for _ in range(wiederholungen * n)]).reshape(wiederholungen, n) * n).astype(int)
    return float(np.std(np.median(x[idx], axis=1), ddof=1))


# ------------------------------------------------------------------ Teil 1: CTM gegen Handformel
def satz(name: str) -> dict:
    return tabelle("handformel")["saetze"][name]


def ctm_hand(name: str, delta: float):
    z = satz(name)["delta"][schluessel(delta)]
    return arr(z["ctm"]), arr(z["hand"])


def abweichung(name: str, delta: float, hand_min: float = 1.0) -> np.ndarray:
    """(CTM − Hand) / Hand über die Profile mit Hand >= hand_min Fz·h."""
    c, h = ctm_hand(name, delta)
    sel = h >= hand_min
    return (c[sel] - h[sel]) / h[sel]


def abweichung_zeile(name: str, delta: float, hand_min: float = 1.0) -> dict:
    rel = abweichung(name, delta, hand_min)
    return {"n": int(len(rel)), "median": float(np.median(rel)), "betrag_max": float(np.abs(rel).max()), "q90_betrag": float(np.quantile(np.abs(rel), 0.9))}


def paare_ueber(name: str, hand_min: float = 1.0, grenze: float = GRENZE_ABWEICHUNG) -> dict:
    """Kriterium A2: Paare (Profil mal Abfall 0, 5, 10, 15 %) mit Hand >= hand_min, davon mit |CTM − Hand| / Hand über der Grenze; größter Betrag."""
    n = ueber = 0
    groesste = 0.0
    for d in DELTAS:
        rel = abweichung(name, d, hand_min)
        n += len(rel)
        ueber += int((np.abs(rel) > grenze).sum())
        groesste = max(groesste, float(np.abs(rel).max()))
    return {"paare": n, "ueber": ueber, "betrag_max": groesste, "erfuellt": ueber <= 0.01 * n}


def ueberlastet(name: str) -> np.ndarray:
    c0, _ = ctm_hand(name, 0.0)
    return c0 >= 1.0


def in_bereich(eps: np.ndarray, bereich) -> np.ndarray:
    lo, hi = BEREICHE[bereich] if isinstance(bereich, str) else bereich
    m = np.ones(len(eps), dtype=bool)
    if lo is not None:
        m &= eps > lo
    if hi is not None:
        m &= eps <= hi
    return m


def vielfaches(name: str, delta: float, bereich="alle") -> np.ndarray:
    """Verzögerung mit Abfall geteilt durch Verzögerung ohne Abfall, Profil für Profil, nur überlastete Profile im ε-Bereich."""
    c0, _ = ctm_hand(name, 0.0)
    c, _ = ctm_hand(name, delta)
    eps = arr(satz(name)["eps"])
    m = ueberlastet(name) & in_bereich(eps, bereich)
    return c[m] / c0[m]


def vielfaches_zeile(name: str, delta: float, bereich="alle") -> dict:
    v = vielfaches(name, delta, bereich)
    return {"n": int(len(v)), "median": float(np.median(v)), "se": boot_se_median(v), "q25": float(np.quantile(v, 0.25)), "q75": float(np.quantile(v, 0.75))}


def eps_median(name: str, bereich="alle") -> dict:
    """Median der Überlast ε (größte Nachfrage über Q_B, geteilt durch Q_B) über dieselben überlasteten Profile wie `vielfaches`."""
    eps = arr(satz(name)["eps"])
    m = ueberlastet(name) & in_bereich(eps, bereich)
    return {"n": int(m.sum()), "median": float(np.median(eps[m]))}


def zahl_ueberlastet(name: str) -> dict:
    eps = arr(satz(name)["eps"])
    return {"profile": int(len(eps)), "mit_spitze_ueber_qb": int((eps > 0).sum()), "ueberlastet": int(ueberlastet(name).sum())}


def konvergenz_zeile(n_zellen: int) -> dict:
    ab = np.array(tabelle("handformel")["konvergenz"][str(n_zellen)])
    return {"n": int(len(ab)), "median": float(np.median(ab)), "max": float(ab.max())}


def greenshields_zeile(delta: float, hand_min: float = 10.0) -> dict:
    """Mit Greenshields: (CTM − Hand) / Hand roh und nach Abzug der Verlangsamung ohne Engpass, über die Profile mit Hand >= hand_min."""
    z = tabelle("handformel")["greenshields"]["delta"][schluessel(delta)]
    c, h, o = arr(z["ctm"]), arr(z["hand"]), arr(z["ctm_ohne_engpass"])
    sel = h >= hand_min
    roh = (c[sel] - h[sel]) / h[sel]
    netto = (c[sel] - o[sel] - h[sel]) / h[sel]
    return {"n": int(sel.sum()), "roh_median": float(np.median(roh)), "netto_median": float(np.median(netto)), "netto_betrag_max": float(np.abs(netto).max()),
            "verlangsamung_median": float(np.median(o[sel]))}


# ------------------------------------------------------------------ Teil 2: Abfallmodelle
def modelle() -> dict:
    return tabelle("modelle")["profile"]


def modell_ctm(modus: str, delta: float) -> np.ndarray:
    return arr(modelle()["modelle"][modus][schluessel(delta)]["ctm"])


def modell_ueberlastet() -> np.ndarray:
    return arr(modelle()["ohne"]) >= 1.0


def modell_vielfaches(modus: str, delta: float) -> np.ndarray:
    m = modell_ueberlastet()
    return modell_ctm(modus, delta)[m] / arr(modelle()["ohne"])[m]


def modell_zeile(modus: str, delta: float) -> dict:
    v = modell_vielfaches(modus, delta)
    return {"n": int(len(v)), "median": float(np.median(v)), "se": boot_se_median(v), "q25": float(np.quantile(v, 0.25)), "q75": float(np.quantile(v, 0.75))}


def modell_paar(modus: str, delta: float, gegen: str = "schwelle") -> dict:
    """Verhältnis der Verzögerung eines Modells zu `schwelle`, Profil für Profil (nur überlastete Profile)."""
    m = modell_ueberlastet()
    r = modell_ctm(modus, delta)[m] / modell_ctm(gegen, delta)[m]
    return {"n": int(len(r)), "median": float(np.median(r)), "min": float(r.min()), "max": float(r.max()), "gleich": int((np.abs(r - 1) < 1e-3).sum())}


def modell_gegen_hand(modus: str, delta: float, hand_min: float = 10.0) -> dict:
    h = arr(modelle()["hand"][schluessel(delta)])
    sel = h >= hand_min
    rel = (modell_ctm(modus, delta)[sel] - h[sel]) / h[sel]
    return {"n": int(sel.sum()), "median": float(np.median(rel)), "betrag_max": float(np.abs(rel).max()), "ueber_3": int((np.abs(rel) > GRENZE_ABWEICHUNG).sum())}


def modell_abfall_profile(modus: str, delta: float) -> int:
    """Zahl der Profile, in denen der Abfall mindestens einen Schritt wirkte (Nullspaltenregel: jedes Modell schaltet)."""
    return int((np.array(modelle()["modelle"][modus][schluessel(delta)]["abfall_schritte"]) > 0).sum())


def modell_gleiche_verzoegerung(modus: str, delta: float, gegen: str = "schwelle") -> int:
    m = modell_ueberlastet()
    a, b = modell_ctm(modus, delta)[m], modell_ctm(gegen, delta)[m]
    return int((np.abs(a / b - 1) < 1e-3).sum())


def rechteck_faelle() -> list:
    return tabelle("modelle")["rechteck"]["faelle"]


def rechteck_fall(eps: float, dauer_min: int) -> dict:
    for f in rechteck_faelle():
        if abs(f["eps"] - eps) < 1e-9 and f["dauer_min"] == dauer_min:
            return f
    raise KeyError((eps, dauer_min))


# ------------------------------------------------------------------ Teil 3: Rückstau auf die Zufahrt
def rueckstau() -> dict:
    return tabelle("rueckstau")["profile"]


def rueckstau_hand_nutzer() -> np.ndarray:
    return arr(rueckstau()["hand_nutzer"])


def rueckstau_zeile(D: int) -> dict:
    r = rueckstau()
    z = r["stauraum"][str(D)]
    hand = rueckstau_hand_nutzer()
    sel = hand >= 1.0
    nutzer, abfahrer, gesamt = arr(z["nutzer"]), arr(z["abfahrer"]), arr(z["gesamt"])
    ue = np.array(z["ueberlauf_schritte"]) > 0
    rel = (nutzer[sel] - hand[sel]) / hand[sel]
    return {
        "D": D, "km": D * DX_KM, "profile": int(len(ue)), "mit_rueckstau": int(ue.sum()),
        "dauer_min": float(np.mean(np.array(z["ueberlauf_schritte"])[ue]) * 10.0 / 60.0) if ue.any() else 0.0,
        "abfahrer": float(abfahrer.sum()), "nutzer": float(nutzer.sum()), "verhaeltnis": float(abfahrer.sum() / nutzer.sum()),
        "je_profil": float(abfahrer[ue].mean()) if ue.any() else 0.0, "abw_median": float(np.median(rel)), "abw_max": float(np.abs(rel).max()),
        "gesamt": float(gesamt.sum()), "n_hand": int(sel.sum()),
    }


def rueckstau_vorhersage(D: int) -> dict:
    """Vorhersage „Rückstau erreicht die Abfahrt“: Hand-Warteschlange der Engpass-Nutzer / (1 − β) Fahrzeuge in der gemischten Schlange, Länge = Fahrzeuge / (ρ_q − μ / v_f)
    gegen den Stauraum D·Δx. Zählung (beide ja / nur Vorhersage / nur CTM / beide nein)."""
    r = rueckstau()
    z = r["stauraum"][str(D)]
    dx = DX_KM
    beta, delta = r["beta"], r["delta"]
    qb = E.q_engpass()
    mu = (1 - delta) * qb
    rho_q = E.rueckstaudichte(mu)
    laenge = arr(r["hand_nutzer_warteschlange"]) / (1 - beta) / (rho_q - mu / 100.0)
    pred = laenge > D * dx
    act = np.array(z["ueberlauf_schritte"]) > 0
    return {"beide_ja": int((pred & act).sum()), "nur_vorhersage": int((pred & ~act).sum()), "nur_ctm": int((~pred & act).sum()), "beide_nein": int((~pred & ~act).sum())}


def rueckstau_rechenfehler() -> dict:
    """Die Handformel mit der Gesamtnachfrage statt der der Engpass-Nutzer, gegen die gemessene Verzögerung (Summe über alle Profile und Stauräume)."""
    r = rueckstau()
    hand_gesamt = float(arr(r["hand_gesamt"]).sum())
    gesamt = [float(arr(r["stauraum"][str(D)]["gesamt"]).sum()) for D in STAURAEUME]
    return {"hand_gesamt": hand_gesamt, "ctm_min": min(gesamt), "ctm_max": max(gesamt), "faktor_min": hand_gesamt / max(gesamt), "faktor_max": hand_gesamt / min(gesamt)}


# ------------------------------------------------------------------ Teil 4: Mikro gegen Makro
def mikro_zelle(satz_name: str, art: str) -> dict:
    return tabelle("mikro")["zellen"][f"{satz_name}|{art}"]


def mikro_zeilen(satz_name: str, art: str) -> list:
    """Zeilen der Zelle: CTM ohne Abfall, mit dem Abfall aus dem Abfluss (falls auswertbar), mit dem auf die Verzögerung kalibrierten Abfall."""
    z = mikro_zelle(satz_name, art)
    b = z["bewertung"]
    mikro_v = arr(b["mikro_verzoegerung"])
    mikro_r = arr(b["mikro_rueckstau_km"])
    sel = mikro_v > 2.0
    zeilen = []
    d_ab, d_vz = z["kal"]["delta_abfluss"], z["kal"]["delta_verzoegerung"]
    kandidaten = [("ohne", 0.0)]
    if d_ab is not None:
        kandidaten.append(("abfluss", d_ab))
    if d_vz != 0.0 and not (d_ab is not None and d_vz == d_ab):
        kandidaten.append(("verzoegerung", d_vz))
    for name, d in kandidaten:
        # der gespeicherte Schlüssel ist f"{d:g}" der in der Bewertung gerechneten δ
        key = schluessel(d)
        c = arr(b["ctm"][key]["verzoegerung"])
        rel = (c[sel] - mikro_v[sel]) / mikro_v[sel]
        zeilen.append({
            "name": name, "delta": d, "n": int(sel.sum()), "median": float(np.median(rel)), "q10": float(np.quantile(rel, 0.1)), "q90": float(np.quantile(rel, 0.9)),
            "betrag_max": float(np.abs(rel).max()), "rang": rangkorrelation(c, mikro_v), "summe": float(c.sum() / mikro_v.sum()),
            "mit_rueckstau": int((mikro_r >= 0.6).sum()), "profile": int(len(mikro_r)),
        })
    return zeilen


def mikro_abfall_abfluss(satz_name: str, art: str) -> dict:
    z = mikro_zelle(satz_name, art)["kal"]
    ok = [a for a in z["abfall_abfluss"] if a is not None]
    return {"auswertbar": len(ok), "profile": len(z["abfall_abfluss"]), "mittel": z["delta_abfluss"], "min": min(ok) if ok else None, "max": max(ok) if ok else None}


def ausreisser_klein() -> dict:
    """Die Paare (Profil mal Abfall 0, 5, 10, 15 %, beide Profilsätze) mit Hand >= 1 Fz·h und |CTM − Hand| / Hand über 3 %: wie groß war ihre größte Warteschlange in der Handrechnung,
    und in wie vielen liegt das CTM über der Hand? Gegenzählung: alle Paare mit Abfall > 0 und einer Warteschlange unter 100 Fz."""
    n = ueber_hand = 0
    qs = []
    for name in ("a", "b"):
        for d in DELTAS:
            z = satz(name)["delta"][schluessel(d)]
            c, h, q = arr(z["ctm"]), arr(z["hand"]), arr(z["hand_warteschlange"])
            rel = (c - h) / np.maximum(h, 1e-9)
            bad = (h >= 1.0) & (np.abs(rel) > GRENZE_ABWEICHUNG)
            n += int(bad.sum())
            ueber_hand += int((rel[bad] > 0).sum())
            qs += list(q[bad])
    klein_n = klein_bad = 0
    for name in ("a", "b"):
        for d in DELTAS[1:]:
            z = satz(name)["delta"][schluessel(d)]
            c, h, q = arr(z["ctm"]), arr(z["hand"]), arr(z["hand_warteschlange"])
            sel = (h >= 1.0) & (q < 100.0)
            klein_n += int(sel.sum())
            klein_bad += int((np.abs((c[sel] - h[sel]) / h[sel]) > GRENZE_ABWEICHUNG).sum())
    return {"paare": n, "ctm_ueber_hand": ueber_hand, "queue_max": float(max(qs)), "unter_100": int(sum(1 for x in qs if x < 100.0)),
            "klein_paare": klein_n, "klein_ueber": klein_bad}
