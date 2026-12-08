"""Erzeugt die eingefrorenen Messreihen `data/kfa_<teil>.json` der Demo und prüft sie (`--check`).

Aufruf (Test-venv, aus dem Demo-Ordner, immer mit `< /dev/null`; `OMP_NUM_THREADS=1`):
    python tools/kfa_make_tables.py --teil handformel|modelle|rueckstau|mikro|alle     schreibt die Dateien neu (Rechenzeit insgesamt rund 5 Minuten)
    python tools/kfa_make_tables.py --check                                       rechnet eine kleine Teilmenge neu und vergleicht (Band, keine Laufzeit)

Zufalls-Seeds (getrennt von allen Seeds der Pläne und der Schwesterdemos, Basis 21061210 + 100000 N mit N = 2, also 21261210 + k): 21261211 Profilsatz A, 21261212 Profilsatz B,
21261213 Abfallmodelle, 21261214 Rückstau auf die Zufahrt, 21261215 Mikro Kalibrierung, 21261216 Mikro Bewertung, 21261217 Greenshields. Das Zufallsgenerator ist SplitMix64
(`kfa_rng`, auf jeder Plattform bitgleich). Nichts wurde abgestimmt: Raster, Seeds und Profilzahlen sind Messreihen, keine Regler.

Kriterien, die VOR dem Lauf festgelegt waren (nach der Planung, nicht neu abgestimmt):
* A2 (Handformel): mindestens 99 % der Paare (Profil mal Abfall 0, 5, 10, 15 %) mit Hand >= 1 Fz·h haben |CTM − Hand| / Hand < 3 %; ebenso bei Hand >= 10 Fz·h. Wird es
  verfehlt, steht das so in der README; das Kriterium wird nicht gelockert.
* Vielfaches: der Median steigt mit dem Abfall und fällt mit der Überlast (ε-Bereiche ≤ 0,10, 0,10 bis 0,25, > 0,25).
* Abfallmodelle: `schwelle`, `hysterese` und `zwei` heißen „nahe beieinander“ nur, wenn die Mediane des Vielfachen innerhalb 0,05 liegen; sonst steht die Zählung da.
* Mikro: „trifft“ heißt Median der relativen Verzögerungsabweichung (CTM − Mikro) / Mikro im Betrag unter 10 % und Rangkorrelation über 0,95. Der Abfall des Original-Satzes
  aus dem Abfluss ist mindestens doppelt so groß wie der des Vergleichssatzes (wenn in beiden auswertbar); die Kalibrierung auf die Verzögerung beseitigt die Überschätzung
  beim Original-Satz (Median innerhalb 10 %). Zellen mit Rückstau >= 0,6 km in weniger als der Hälfte der Profile zählen nicht als Treffer."""

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import kfa_ctm as K  # noqa: E402
import kfa_engpass as E  # noqa: E402
import kfa_mikro as M  # noqa: E402
import kfa_rng as R  # noqa: E402

DATA = WURZEL / "data"
SEEDS = {"satz_a": 21261211, "satz_b": 21261212, "modelle": 21261213, "rueckstau": 21261214, "mikro_kal": 21261215, "mikro_eval": 21261216, "greenshields": 21261217}
N_PROFILE = {"satz_a": 240, "satz_b": 240, "modelle": 150, "rueckstau": 120, "greenshields": 60}
DELTAS = (0.0, 0.05, 0.10, 0.15)
DELTAS_MODELLE = (0.05, 0.10, 0.15)
BETA, DELTA_RUECKSTAU, STAURAEUME = 0.2, 0.10, (40, 20, 10, 5, 2)
N_KONVERGENZ = 60
N_KAL, N_EVAL = 20, 20
TEILE = {}


def log(text):
    print(text, flush=True)


def teil(name):
    def deko(f):
        TEILE[name] = f
        return f
    return deko


def profile(seed, n, fd=None):
    rng = R.SplitMix64(seed)
    qb = E.q_engpass(fd)
    return [E.profil(rng, qb) for _ in range(n)]


def zahl(x):
    """JSON-fähig: nan und unendlich als None."""
    x = float(x)
    return x if math.isfinite(x) else None


# ------------------------------------------------------------------ Teil 1: CTM gegen Handformel (Vielfaches, Konvergenz, Greenshields)
def reihe_handformel(profs, deltas=DELTAS, fd=None):
    qb = E.q_engpass(fd)
    aus = {"eps": [zahl(m["eps"]) for _, m in profs], "l0": [zahl(m["l0"]) for _, m in profs], "delta": {}}
    for d in deltas:
        ctm, hand, rueck, qh, bil, fl = [], [], [], [], [], []
        for lam, _ in profs:
            r = E.lauf_engpass(lam, d, fd=fd)
            h = E.hand_lauf(lam, qb, d)
            ctm.append(r.verzoegerung); hand.append(h.flaeche); rueck.append(r.rueckstau_km); qh.append(h.warteschlange_max)
            bil.append(abs(r.bilanz)); fl.append(r.abfall_schritte)
        aus["delta"][f"{d:g}"] = {"ctm": ctm, "hand": hand, "rueckstau_km": rueck, "hand_warteschlange": qh, "bilanz": bil, "abfall_schritte": fl}
    return aus


def konvergenz(profs):
    """Betrag der relativen Abweichung CTM − Hand bei N = 36 (Δt 20 s, Zellen 0,556 km) und N = 72 (Δt 10 s), Hand >= 1 Fz·h, Abfall 5, 10, 15 %."""
    qb = E.q_engpass()
    aus = {}
    for n, b0, dt_s in ((36, 33, 20.0), (72, 66, 10.0)):
        ab = []
        for lam, _ in profs:
            l2 = lam.reshape(-1, 2).mean(axis=1) if dt_s == 20.0 else lam
            for d in (0.05, 0.10, 0.15):
                r = E.lauf_engpass(l2, d, n_zellen=n, b0=b0, dt_s=dt_s)
                h = E.hand_lauf(l2, qb, d, dt_s=dt_s).flaeche
                if h >= 1.0:
                    ab.append(abs(r.verzoegerung - h) / h)
        aus[str(n)] = ab
    return aus


def greenshields_reihe(profs, fd):
    """Voraussetzung Dreieck: mit Greenshields gilt die Handformel nicht (freie Fahrt ist bei hoher Dichte langsamer als v_f)."""
    qb = E.q_engpass(fd)
    aus = {"qb": qb, "delta": {}}
    for d in (0.0, 0.10):
        ctm, hand, ohne = [], [], []
        for lam, _ in profs:
            ctm.append(E.lauf_engpass(lam, d, fd=fd).verzoegerung)
            ohne.append(E.lauf_engpass(lam, 0.0, fd=fd, spuren_engpass=3).verzoegerung)
            hand.append(E.hand_lauf(lam, qb, d).flaeche)
        aus["delta"][f"{d:g}"] = {"ctm": ctm, "hand": hand, "ctm_ohne_engpass": ohne}
    return aus


@teil("handformel")
def teil_handformel():
    daten = {"seeds": {"a": SEEDS["satz_a"], "b": SEEDS["satz_b"], "greenshields": SEEDS["greenshields"]}, "saetze": {}}
    for name, key in (("a", "satz_a"), ("b", "satz_b")):
        t0 = time.time()
        profs = profile(SEEDS[key], N_PROFILE[key])
        daten["saetze"][name] = reihe_handformel(profs)
        if name == "a":
            daten["konvergenz"] = {"profile": N_KONVERGENZ, **konvergenz(profs[:N_KONVERGENZ])}
        log(f"handformel Satz {name}: {time.time() - t0:.0f} s")
    gs = K.greenshields()
    daten["greenshields"] = greenshields_reihe(profile(SEEDS["greenshields"], N_PROFILE["greenshields"], gs), gs)
    return daten


# ------------------------------------------------------------------ Teil 2: Abfallmodelle
def reihe_modelle(profs):
    qb = E.q_engpass()
    aus = {"eps": [zahl(m["eps"]) for _, m in profs], "ohne": [E.lauf_engpass(lam, 0.0).verzoegerung for lam, _ in profs], "modelle": {}, "hand": {}}
    for d in DELTAS_MODELLE:
        aus["hand"][f"{d:g}"] = [E.hand_lauf(lam, qb, d).flaeche for lam, _ in profs]
    for m in E.MODELLE:
        aus["modelle"][m] = {}
        for d in DELTAS_MODELLE:
            laeufe = [E.lauf_engpass(lam, d, m) for lam, _ in profs]
            aus["modelle"][m][f"{d:g}"] = {"ctm": [r.verzoegerung for r in laeufe], "abfall_schritte": [r.abfall_schritte for r in laeufe],
                                           "bilanz": [abs(r.bilanz) for r in laeufe]}
    return aus


def reihe_rechteck():
    """Rechteckspitze auf Grundlast 0,6 Q_B: Vielfaches im CTM gegen die geschlossene Form, für zwei Horizonte: `kurz` (Nachfrage endet 1 h nach der Spitze, wie in der Planung)
    und `lang` (Grundlast bis zum Abbau der Warteschlange)."""
    qb = E.q_engpass()
    l = 0.6
    aus = {"grundlast": l, "faelle": []}
    for eps in (0.05, 0.20, 0.40):
        for dauer_min in (15, 30, 60, 120):
            dauer = dauer_min / 60.0
            kurz = E.rechteck(l * qb, (1 + eps) * qb, 0.5, dauer, 0.5 + dauer + 1.0)
            ohne_kurz = E.lauf_engpass(kurz, 0.0).verzoegerung
            fall = {"eps": eps, "dauer_min": dauer_min, "delta": {}}
            for d in DELTAS_MODELLE:
                lang = E.rechteck_profil_qb(l, eps, dauer, d, qb)
                ohne_lang = E.lauf_engpass(lang, 0.0).verzoegerung
                zeile = {"formel": E.vielfaches_formel(eps, d, l), "ohne_kurz": ohne_kurz, "ohne_lang": ohne_lang}
                for name, lam, ohne in (("kurz", kurz, ohne_kurz), ("lang", lang, ohne_lang)):
                    zeile[name] = {m: E.lauf_engpass(lam, d, m).verzoegerung / ohne for m in ("schwelle", "zwei", "zeitbegrenzt")}
                fall["delta"][f"{d:g}"] = zeile
            aus["faelle"].append(fall)
    return aus


@teil("modelle")
def teil_modelle():
    t0 = time.time()
    daten = {"seed": SEEDS["modelle"], "profile": reihe_modelle(profile(SEEDS["modelle"], N_PROFILE["modelle"]))}
    log(f"modelle Profile: {time.time() - t0:.0f} s")
    daten["rechteck"] = reihe_rechteck()
    return daten


# ------------------------------------------------------------------ Teil 3: Rückstau auf die Zufahrt
def reihe_rueckstau(profs):
    qb = E.q_engpass()
    aus = {"beta": BETA, "delta": DELTA_RUECKSTAU, "eps": [zahl(m["eps"]) for _, m in profs], "hand_nutzer": [], "hand_nutzer_warteschlange": [], "hand_gesamt": [], "stauraum": {}}
    for lam, _ in profs:
        hn = E.hand_lauf((1 - BETA) * lam, qb, DELTA_RUECKSTAU)
        aus["hand_nutzer"].append(hn.flaeche); aus["hand_nutzer_warteschlange"].append(hn.warteschlange_max)
        aus["hand_gesamt"].append(E.hand_lauf(lam, qb, DELTA_RUECKSTAU).flaeche)
    for D in STAURAEUME:
        laeufe = [E.lauf_engpass(lam, DELTA_RUECKSTAU, abzweig=E.B0 - D, beta=BETA) for lam, _ in profs]
        aus["stauraum"][str(D)] = {
            "gesamt": [r.verzoegerung for r in laeufe], "nutzer": [r.d_engpass_nutzer for r in laeufe], "abfahrer": [r.d_abfahrer for r in laeufe],
            "ueberlauf_schritte": [r.ueberlauf_schritte for r in laeufe], "rueckstau_km": [r.rueckstau_km for r in laeufe], "zugang_max": [r.zugang_max for r in laeufe],
            "bilanz": [abs(r.bilanz) for r in laeufe]}
    return aus


@teil("rueckstau")
def teil_rueckstau():
    return {"seed": SEEDS["rueckstau"], "profile": reihe_rueckstau(profile(SEEDS["rueckstau"], N_PROFILE["rueckstau"]))}


# ------------------------------------------------------------------ Teil 4: Mikro gegen Makro
def wahl_delta_verzoegerung(zeilen_kal, tab_fit_raster=M.RASTER):
    """Kalibrierung auf die Verzögerung: das Raster-δ, das den Betrag des Medians der relativen Abweichung (CTM − Mikro) / Mikro auf den Kalibrierprofilen am kleinsten macht."""
    mikro = np.array([z["mikro_verzoegerung"] for z in zeilen_kal])
    sel = mikro > 2.0
    fit = {}
    for dg in tab_fit_raster:
        ctm = np.array([z["ctm"][dg]["verzoegerung"] for z in zeilen_kal])
        fit[dg] = float(np.median((ctm[sel] - mikro[sel]) / mikro[sel])) if sel.sum() else float("nan")
    if not sel.sum():
        return 0.0, fit, False
    gewaehlt = min(tab_fit_raster, key=lambda g: abs(fit[g]))
    return gewaehlt, fit, gewaehlt in (tab_fit_raster[0], tab_fit_raster[-1])


def zelle_mikro(satz, art):
    """Eine Zelle (Parametersatz, Engpassart): Kalibrierung (Abfall aus dem Abfluss und auf die Verzögerung), dann die Bewertungsprofile mit den gewählten δ."""
    P = M.SAETZE[satz]
    tab0 = M.idm_tabelle(P["T"], M.V0, P)
    versatz = (0 if art == "zeitluecke" else 7) + (0 if satz == "vergleich" else 13)
    rk, re_ = R.SplitMix64(SEEDS["mikro_kal"] + versatz), R.SplitMix64(SEEDS["mikro_eval"] + versatz)
    kal = [M.ziehe_fall(rk, art, P, tab0) for _ in range(N_KAL)]
    bew = [M.ziehe_fall(re_, art, P, tab0) for _ in range(N_EVAL)]
    zeilen_kal = [M.beide_laeufe(f, P, tab0, M.RASTER) for f in kal]
    abfall_abfluss = [1.0 - z["q_aus"] / f["q1"] if not np.isnan(z["q_aus"]) else None for z, f in zip(zeilen_kal, kal)]
    ok = [a for a in abfall_abfluss if a is not None]
    d_abfluss = float(np.mean(ok)) if ok else None
    d_verz, fit, am_rand = wahl_delta_verzoegerung(zeilen_kal)
    deltas = [0.0]
    if d_abfluss is not None:
        deltas.append(d_abfluss)
    if d_verz != 0.0 and not (d_abfluss is not None and d_verz == d_abfluss):
        deltas.append(d_verz)
    zeilen = [M.beide_laeufe(f, P, tab0, tuple(deltas)) for f in bew]
    return {
        "satz": satz, "art": art, "kapazitaet_fd": tab0.q_max, "rho_c": tab0.rho_c, "rho_j": tab0.rho_j,
        "kal": {"abfall_abfluss": abfall_abfluss, "delta_abfluss": d_abfluss, "fit": {f"{g:g}": zahl(v) for g, v in fit.items()}, "delta_verzoegerung": d_verz, "am_rand": am_rand},
        "bewertung": {
            "deltas": deltas, "n_fz": [z["n_fz"] for z in zeilen], "alle_raus": all(z["alle_raus"] for z in zeilen), "kleinster_abstand": min(z["kleinster_abstand"] for z in zeilen),
            "mikro_verzoegerung": [z["mikro_verzoegerung"] for z in zeilen], "mikro_rueckstau_km": [z["mikro_rueckstau_km"] for z in zeilen],
            "ctm": {f"{d:g}": {"verzoegerung": [z["ctm"][d]["verzoegerung"] for z in zeilen], "rueckstau_km": [z["ctm"][d]["rueckstau_km"] for z in zeilen],
                               "bilanz": [abs(z["ctm"][d]["bilanz"]) for z in zeilen]} for d in deltas}},
    }


@teil("mikro")
def teil_mikro():
    daten = {"seeds": {"kalibrierung": SEEDS["mikro_kal"], "bewertung": SEEDS["mikro_eval"]}, "profile_je_zelle": {"kalibrierung": N_KAL, "bewertung": N_EVAL}, "zellen": {}}
    for satz in M.SAETZE:
        for art in ("zeitluecke", "wunschgeschwindigkeit"):
            t0 = time.time()
            daten["zellen"][f"{satz}|{art}"] = zelle_mikro(satz, art)
            log(f"mikro {satz} {art}: {time.time() - t0:.0f} s")
    return daten


# ------------------------------------------------------------------ Schreiben und Prüfen
def schreiben(name, daten):
    DATA.mkdir(exist_ok=True)
    text = json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + "\n"
    with open(DATA / f"kfa_{name}.json", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def lesen(name):
    return json.loads((DATA / f"kfa_{name}.json").read_text(encoding="utf-8"))


def gleich(a, b, pfad, fehler, rel=1e-7):
    """Rekursiver Vergleich mit relativer Toleranz (Band, keine Bit-Gleichheit: Linux und Windows rechnen die letzte Binärstelle verschieden)."""
    if isinstance(a, dict):
        if set(a) != set(b):
            fehler.append(f"{pfad}: Schlüssel {sorted(a)[:4]} gegen {sorted(b)[:4]}")
            return
        for k in a:
            gleich(a[k], b[k], f"{pfad}/{k}", fehler, rel)
    elif isinstance(a, (list, tuple)):
        if len(a) != len(b):
            fehler.append(f"{pfad}: Länge {len(a)} gegen {len(b)}")
            return
        for i, (x, y) in enumerate(zip(a, b)):
            gleich(x, y, f"{pfad}[{i}]", fehler, rel)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        if abs(a - b) > rel * max(abs(a), abs(b), 1e-300) and abs(a - b) > 1e-9:
            fehler.append(f"{pfad}: {a} gegen {b}")
    elif a != b:
        fehler.append(f"{pfad}: {a} gegen {b}")


def vorderteil(reihe, n):
    """Die ersten n Profile einer gespeicherten Reihe (rekursiv, Listen der Länge >= n gekürzt)."""
    if isinstance(reihe, dict):
        return {k: vorderteil(v, n) for k, v in reihe.items()}
    if isinstance(reihe, list):
        return reihe[:n]
    return reihe


def pruefen(n=8):
    """`--check`: je Teil die ersten n Profile neu rechnen und mit den gespeicherten Zahlen vergleichen."""
    fehler, geprueft = [], 0
    g = lesen("handformel")
    for name, key in (("a", "satz_a"), ("b", "satz_b")):
        neu = reihe_handformel(profile(SEEDS[key], n))
        gleich(neu, vorderteil(g["saetze"][name], n), f"handformel/{name}", fehler)
        geprueft += n * len(DELTAS)
    gs = K.greenshields()
    neu = greenshields_reihe(profile(SEEDS["greenshields"], 3, gs), gs)
    gleich(neu, vorderteil(g["greenshields"], 3), "handformel/greenshields", fehler)
    geprueft += 3
    m = lesen("modelle")
    neu = reihe_modelle(profile(SEEDS["modelle"], n))
    gleich(neu, vorderteil(m["profile"], n), "modelle/profile", fehler)
    geprueft += n * (1 + len(E.MODELLE) * len(DELTAS_MODELLE))
    r = lesen("rueckstau")
    neu = reihe_rueckstau(profile(SEEDS["rueckstau"], n))
    gleich(neu, vorderteil(r["profile"], n), "rueckstau/profile", fehler)
    geprueft += n * len(STAURAEUME)
    mi = lesen("mikro")
    zelle = mi["zellen"]["original|zeitluecke"]
    P = M.SAETZE["original"]
    tab0 = M.idm_tabelle(P["T"], M.V0, P)
    rk = R.SplitMix64(SEEDS["mikro_eval"] + 13)         # Versatz der Zelle (original, zeitluecke) wie in `zelle_mikro`
    fall = M.ziehe_fall(rk, "zeitluecke", P, tab0)
    lauf = M.beide_laeufe(fall, P, tab0, (0.0,))
    gleich(lauf["mikro_verzoegerung"], zelle["bewertung"]["mikro_verzoegerung"][0], "mikro/mikro_verzoegerung[0]", fehler, rel=1e-4)
    gleich(lauf["ctm"][0.0]["verzoegerung"], zelle["bewertung"]["ctm"]["0"]["verzoegerung"][0], "mikro/ctm[0]", fehler, rel=1e-6)
    geprueft += 2
    for f in fehler:
        log(f"FEHLER {f}")
    log(f"GESAMT: {geprueft} Prüfungen, {len(fehler)} Fehler")
    return 1 if fehler else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--teil", choices=[*TEILE, "alle"])
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        sys.exit(pruefen())
    if not a.teil:
        ap.error("--teil oder --check angeben")
    for name in (TEILE if a.teil == "alle" else [a.teil]):
        t0 = time.time()
        schreiben(name, TEILE[name]())
        log(f"Teil {name}: {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
