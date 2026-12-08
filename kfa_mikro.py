"""Mikromodell gegen Makromodell an einem Engpass (nur für den eingefrorenen Absatz „Mikro gegen Makro“; keine Live-Läufe in der App).

Mikro: Intelligent Driver Model (IDM) mit einzelnen Fahrzeugen auf einer offenen Strecke von 10 km, Engpass ab km 6,0 über 0,6 bis 1,4 km (3 bis 7 Zellen zu 0,2 km).
Makro: CTM (Godunov) mit dem aus demselben IDM abgeleiteten Gleichgewichts-Fundamentaldiagramm (tabelliert), gleiche Nachfrage, Zeitschritt 6 s, Zellen 0,2 km.
Zwei Engpassarten: „Zeitlücke“ (die Zeitlücke T ist lokal um den Faktor 1,25 bis 1,45 größer) und „Wunschgeschwindigkeit“ (v_0 lokal 70 bis 90 km/h).
Zwei Parametersätze: `ORIGINAL` (Tabelle I bei Treiber, Hennecke, Helbing 2000: T = 1,6 s, a = 0,73 m/s², b = 1,67 m/s², l = 5 m, v_0 = 120 km/h, s_0 = 2 m; nur Teile über
eine automatische Zusammenfassung gelesen, nicht im Volltext des Aufsatzes) und `VERGLEICH` (T = 1,5 s, a = 1,4, b = 2,0, s_0 = 2 m: ein eigener Vergleichssatz, nicht aus einer Quelle).
Alle Werte sind Annahmen auf erfundenen Daten. Das aus dem IDM abgeleitete Diagramm hat je Spur eine andere Kapazität als das Dreieck der Demo."""

import numpy as np

import kfa_rng as R

V0 = 120.0 / 3.6                # Wunschgeschwindigkeit (m/s)
SAETZE = {
    "vergleich": dict(T=1.5, s0=2.0, a=1.4, b=2.0, l=5.0),
    "original": dict(T=1.6, s0=2.0, a=0.73, b=1.67, l=5.0),
}
L_KM, XA_KM = 10.0, 6.0
CTM_DT_S = 6.0
RASTER = (0.0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.15)     # Raster des Abfalls für die Kalibrierung


def gleich(rng: R.SplitMix64, lo: float, hi: float) -> float:
    return lo + (hi - lo) * rng.random()


class Tabelle:
    """Tabelliertes Fundamentaldiagramm (Dichte in Fz/km, Fluss in Fz/h) mit Senden und Empfangen wie das Dreieck."""

    def __init__(self, rho, qv):
        o = np.argsort(rho)
        self.rho, self.qv = np.asarray(rho)[o], np.asarray(qv)[o]
        k = int(np.argmax(self.qv))
        self.rho_c, self.q_max, self.rho_j = float(self.rho[k]), float(self.qv[k]), float(self.rho[-1])

    def q(self, r):
        return np.interp(r, self.rho, self.qv)

    def senden(self, r):
        return self.q(np.minimum(r, self.rho_c))

    def empfangen(self, r):
        return self.q(np.maximum(r, self.rho_c))


def s_gleichgewicht(v, T, v0, P):
    """Gleichgewichtsabstand s_e(v) = (s_0 + v T) / sqrt(1 − (v / v_0)^4) (m)."""
    return (P["s0"] + v * T) / np.sqrt(1.0 - (v / v0) ** 4)


def idm_tabelle(T, v0, P, n=4001) -> Tabelle:
    """Gleichgewichts-Fundamentaldiagramm des IDM: ρ = 1000 / (s_e(v) + l), q = v ρ."""
    v = np.linspace(0.0, v0 * (1 - 1e-12), n)
    rho = 1000.0 / (s_gleichgewicht(v, T, v0, P) + P["l"])
    q = 3600.0 * v * rho / 1000.0
    return Tabelle(np.concatenate([[0.0], rho[::-1]]), np.concatenate([[0.0], q[::-1]]))


def beschleunigung(x, v, T, v0, P):
    """IDM-Beschleunigung aller Fahrzeuge (Index 0 = vorderstes; es hat freie Strecke). T und v0 dürfen je Fahrzeug verschieden sein. Untergrenze −9 m/s²."""
    n = len(x)
    s = np.empty(n)
    dv = np.zeros(n)
    s[0] = 1e9
    if n > 1:
        s[1:] = x[:-1] - x[1:] - P["l"]
        dv[1:] = v[1:] - v[:-1]
    s = np.maximum(s, 0.1)
    s_stern = np.maximum(P["s0"] + v * T + v * dv / (2.0 * np.sqrt(P["a"] * P["b"])), P["s0"])
    a = P["a"] * (1.0 - (v / v0) ** 4 - (s_stern / s) ** 2)
    return np.maximum(a, -9.0), s


def beschleunigung_skalar(v, v_vor, s, T, v0, P):
    """Dieselbe Formel für ein Fahrzeug (zweite Rechnung für den Vergleichstest)."""
    s_stern = max(P["s0"] + v * T + v * (v - v_vor) / (2.0 * (P["a"] * P["b"]) ** 0.5), P["s0"])
    return P["a"] * (1.0 - (v / v0) ** 4 - (s_stern / s) ** 2)


def _v_frei(tab, q):
    k = int(np.argmax(tab.qv))
    qv = min(q, tab.q_max)
    r = float(np.interp(qv, tab.qv[:k + 1], tab.rho[:k + 1]))
    return V0 if r <= 1e-9 else (qv / r) / 3.6


def nachfrage_funktion(p):
    """Nachfrage (Fz/h) als Gauß-Spitze: l0 + (lp − l0) exp(−½ ((t − c) / s)²), t in h."""
    def f(t_h):
        return p["l0"] + (p["lp"] - p["l0"]) * np.exp(-0.5 * ((t_h - p["c"]) / p["s"]) ** 2)
    return f


def mikro(lamf, t_ende_s, P, tab0, T1, v01, xa, xb, laenge=10000.0, dt=0.2, rl=100.0, zelle=200.0, schwelle_kmh=50.0, schnappschuss=30, nachlauf_s=3600.0):
    """IDM-Lauf mit lokalem Engpass zwischen xa und xb (Übergang über `rl` Meter). Rückgabe: Ankunfts- und Ausfahrtszeiten, Staulänge je Schnappschuss, Detektorzeiten."""
    T0 = P["T"]
    tt = np.arange(0.0, t_ende_s + 1e-9, 0.5)
    lam = np.array([lamf((t + 0.25) / 3600.0) for t in tt[:-1]]) / 3600.0
    A = np.concatenate([[0.0], np.cumsum(lam * 0.5)])
    n_ges = int(np.floor(A[-1] + 1e-12))
    t_an = np.interp(np.arange(1, n_ges + 1), A, tt)
    t_aus = np.full(n_ges, np.nan)
    t_det = np.full(n_ges, np.nan)
    x = np.zeros(0); v = np.zeros(0); vid = np.zeros(0, dtype=int)
    nxt = 0; t = 0.0; k = 0; kleinster_abstand = 1e9
    xd = xb + 300.0
    qlen, tsnap = [], []
    nc = int(xa // zelle)
    nzell = int(laenge // zelle)
    while True:
        if nxt < n_ges and t_an[nxt] <= t:
            vf = _v_frei(tab0, lamf(t / 3600.0))
            if len(x) == 0:
                x = np.array([0.0]); v = np.array([vf]); vid = np.array([nxt]); nxt += 1
            else:
                v_ein = min(vf, v[-1])
                noetig = 0.9 * float(s_gleichgewicht(min(v_ein, V0 * 0.999), T0, V0, P))
                if x[-1] - P["l"] >= noetig:
                    x = np.append(x, 0.0); v = np.append(v, v_ein); vid = np.append(vid, nxt); nxt += 1
        if len(x) == 0 and nxt >= n_ges:
            break
        if t > t_ende_s + nachlauf_s:
            break
        if len(x) > 0:
            g = np.clip((x - (xa - rl)) / rl, 0.0, 1.0) * np.clip(((xb + rl) - x) / rl, 0.0, 1.0)
            Ti = T0 + (T1 - T0) * g
            v0i = V0 + (v01 - V0) * g
            a, s = beschleunigung(x, v, Ti, v0i, P)
            if len(x) > 1:
                kleinster_abstand = min(kleinster_abstand, float(s[1:].min()))
            vn = v + a * dt
            steht = vn < 0.0
            xn = x + np.where(steht, v * v / (2.0 * np.maximum(-a, 1e-9)), v * dt + 0.5 * a * dt * dt)
            vn = np.maximum(vn, 0.0)
            quer = (x < xd) & (xn >= xd)
            if quer.any():
                for i in np.where(quer)[0]:
                    t_det[vid[i]] = t + dt * (xd - x[i]) / max(xn[i] - x[i], 1e-9)
            raus = int(np.sum(xn > laenge))
            if raus:
                for i in range(raus):
                    t_aus[vid[i]] = t + dt * (laenge - x[i]) / max(xn[i] - x[i], 1e-9)
                xn, vn, vid = xn[raus:], vn[raus:], vid[raus:]
            x, v = xn, vn
        t += dt
        k += 1
        if k % schnappschuss == 0:
            if len(x):
                idx = np.minimum((x // zelle).astype(int), nzell - 1)
                cnt = np.bincount(idx, minlength=nzell)
                sm = np.bincount(idx, weights=v, minlength=nzell)
                with np.errstate(invalid="ignore", divide="ignore"):
                    mv = np.where(cnt > 0, sm / np.maximum(cnt, 1), np.inf) * 3.6
                qlen.append(int(np.sum(mv[:nc] < schwelle_kmh)))
            else:
                qlen.append(0)
            tsnap.append(t)
    return {"t_an": t_an, "t_aus": t_aus, "t_det": t_det, "qlen": np.array(qlen), "t_snap": np.array(tsnap), "kleinster_abstand": kleinster_abstand,
            "n_fz": n_ges, "t_ende": t}


def ctm_tabelle(tab0: Tabelle, tab1: Tabelle, nz: int, lam_h, delta: float):
    """CTM mit Zellen zu 0,2 km (Δt 6 s, 120 km/h): Engpasszellen b0 … b0 + nz − 1 mit `tab1`, Abfall `schwelle` (Senden der Vorzelle > Kapazität der Engpasstabelle)."""
    dt = CTM_DT_S / 3600.0
    dx = 120.0 * dt
    n = int(round(L_KM / dx)); b0 = int(round(XA_KM / dx))
    maske = np.zeros(n, dtype=bool); maske[b0:b0 + nz] = True
    rho = np.zeros(n); zugang = 0.0
    q1 = tab1.q_max; kap = (1 - delta) * q1
    F = np.empty(n + 1)
    k_ges = len(lam_h)
    s_strecke = s_zugang = n_ein = b_ein = b_aus = 0.0
    kette_max = 0
    k = 0
    while True:
        lm = lam_h[k] if k < k_ges else 0.0
        if k >= k_ges and rho.sum() * dx + zugang < 1e-6:
            break
        if k > k_ges + 20000:
            break
        S = np.where(maske, tab1.senden(rho), tab0.senden(rho))
        Rv = np.where(maske, tab1.empfangen(rho), tab0.empfangen(rho))
        if delta > 0 and S[b0 - 1] > q1 * (1 + 1e-9):
            S[maske] = np.minimum(S[maske], kap); Rv[maske] = np.minimum(Rv[maske], kap)
        F[1:n] = np.minimum(S[:-1], Rv[1:])
        F[0] = min(zugang / dt + lm, Rv[0]); F[n] = S[n - 1]
        rho = rho + dt / dx * (F[:-1] - F[1:])
        zugang += dt * (lm - F[0])
        if -1e-9 < zugang < 0:
            zugang = 0.0
        b_ein += dt * lm; b_aus += dt * F[n]
        s_strecke += dt * rho.sum() * dx; s_zugang += dt * zugang; n_ein += dt * lm
        sp = np.where(rho[:b0] > 1e-9, tab0.q(rho[:b0]) / np.maximum(rho[:b0], 1e-9), 1e9)
        kette = int(np.sum((rho[:b0] > tab0.rho_c) & (sp < 50.0)))
        kette_max = max(kette_max, kette)
        k += 1
    verzoegerung = s_strecke + s_zugang - n_ein * n * dt
    return {"verzoegerung": verzoegerung, "rueckstau_km": kette_max * dx, "bilanz": b_ein - b_aus - (rho.sum() * dx + zugang)}


def ziehe_fall(rng: R.SplitMix64, art: str, P, tab0: Tabelle) -> dict:
    """Ein Engpassfall: Zahl der Engpasszellen (3 bis 7), Engpassart (`zeitluecke` oder `wunschgeschwindigkeit`) mit ihrem Parameter und die Nachfrage (Gauß-Spitze)."""
    nz = 3 + rng.below(5)
    if art == "zeitluecke":
        tau = gleich(rng, 1.25, 1.45)
        T1, v01, par = P["T"] * tau, V0, tau
        tab1 = idm_tabelle(T1, V0, P)
    else:
        v01_kmh = gleich(rng, 70.0, 90.0)
        T1, v01, par = P["T"], v01_kmh / 3.6, v01_kmh
        tab1 = idm_tabelle(P["T"], v01, P)
    q1 = tab1.q_max
    lp = min(gleich(rng, 1.05, 1.30) * q1, 0.97 * tab0.q_max)
    l0 = gleich(rng, 0.50, 0.75) * q1
    return {"art": art, "par": par, "nz": nz, "T1": T1, "v01": v01, "tab1": tab1, "q1": q1,
            "p": {"l0": l0, "lp": lp, "c": gleich(rng, 0.25, 0.40), "s": gleich(rng, 0.06, 0.15)}}


def beide_laeufe(fall: dict, P, tab0: Tabelle, deltas) -> dict:
    """Mikro- und CTM-Läufe zum selben Fall: Verzögerung (Fz·h, Zeit im System minus Fahrt mit v_0), längster Rückstau (km), Abfluss während des Rückstaus."""
    p = fall["p"]
    t_ende = p["c"] + 4.0 * p["s"] + 0.15
    xb = (XA_KM + fall["nz"] * 0.2) * 1000.0
    lf = nachfrage_funktion(p)
    m = mikro(lf, t_ende * 3600.0, P, tab0, fall["T1"], fall["v01"], XA_KM * 1000.0, xb, laenge=L_KM * 1000.0)
    alle_raus = not np.isnan(m["t_aus"]).any()
    n_fz = m["n_fz"]
    verz = np.nansum(m["t_aus"] - m["t_an"]) / 3600.0 - n_fz * (L_KM * 1000.0 / V0) / 3600.0
    rueck_km = float(m["qlen"].max()) * 0.2 if len(m["qlen"]) else 0.0
    sel = m["t_snap"][m["qlen"] >= 3] if len(m["qlen"]) else np.array([])
    q_aus = np.nan
    if len(sel) and (sel[-1] - sel[0]) >= 300.0:
        ta, tb = sel[0], sel[-1]
        q_aus = int(np.sum((m["t_det"] >= ta) & (m["t_det"] <= tb))) / (tb - ta) * 3600.0
    dt_h = CTM_DT_S / 3600.0
    lam = np.array([lf((k + 0.5) * dt_h) for k in range(int(round(t_ende / dt_h)))])
    return {"mikro_verzoegerung": verz, "mikro_rueckstau_km": rueck_km, "n_fz": n_fz, "alle_raus": alle_raus, "kleinster_abstand": m["kleinster_abstand"], "q_aus": q_aus,
            "ctm": {d: ctm_tabelle(tab0, fall["tab1"], fall["nz"], lam, d) for d in deltas}}


def rangkorrelation(x, y) -> float:
    """Spearman-Rangkorrelation (Pearson-Korrelation der mittleren Ränge)."""
    def raenge(a):
        a = np.asarray(a, dtype=float)
        order = np.argsort(a, kind="mergesort")
        r = np.empty(len(a))
        r[order] = np.arange(len(a), dtype=float)
        for wert in np.unique(a):                            # Bindungen: mittlerer Rang
            m = a == wert
            if m.sum() > 1:
                r[m] = r[m].mean()
        return r
    rx, ry = raenge(x), raenge(y)
    return float(np.corrcoef(rx, ry)[0, 1])
