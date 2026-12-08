"""Kern der Demo: Engpass mit Kapazitätsabfall im Zelltransmissionsmodell (CTM), die Handrechnung am Warteschlangendiagramm und die Formeln dazu.

Einheiten: km, h, Fahrzeuge (Fz), Dichte in Fz/km, Fluss in Fz/h, Verzögerung in Fahrzeugstunden (Fz·h; 1 Fz·h = 3600 Fz·s).
Das Fundamentaldiagramm je Spur kommt aus dem CTM-Kern `kfa_ctm` (Dreieck 100 / 20 / 150: Kapazität 2500 Fz/h je Spur). Die Strecke hat vor und hinter dem
Engpass 3 Spuren und in der Engpasszelle 2 Spuren (Q_B = 5000 Fz/h); Zeitschritt Δt = Δx / v_f (CFL-Zahl 1), Δt = 10 s, Δx = 0,278 km, 72 Zellen auf 20 km,
Engpass in Zelle 66.

Zähleinheit der Verzögerung (beide Seiten gleich benannt):
* Hand = Fläche zwischen Zufluss- und Abflusskurve (Warteschlangendiagramm, Punktwarteschlange): Summe Warteschlange · Zeit.
* CTM = Zeit im System minus freie Fahrzeit, einschließlich der vertikalen Warteschlange am Zugang (in den Profilen des Generators bis zu rund 175 Fz, bei langen Rechteckspitzen mehr; sie ist in der Verzögerung enthalten).

Abfallmodelle (Annahmen, keine Messwerte): `schwelle`, `hysterese`, `zwei`, `zeitbegrenzt`; siehe `AbfallZustand`."""

import math
from dataclasses import dataclass, field

import numpy as np

import kfa_ctm as K
import kfa_rng as R

SPUREN_VOR, SPUREN_ENGPASS = 3, 2
N_ZELLEN, B0, DT_S = 72, 66, 10.0
HORIZONT_H = 5.0
MODELLE = ("schwelle", "hysterese", "zwei", "zeitbegrenzt")
ZEITBEGRENZUNG_S = 900.0     # `zeitbegrenzt`: Abfall höchstens 15 min je Rückstau (reine Annahme)


def fd_standard() -> K.Diagramm:
    return K.dreieck()


def q_engpass(fd: K.Diagramm | None = None, spuren: int = SPUREN_ENGPASS) -> float:
    """Kapazität des Engpasses Q_B in Fz/h (Spuren mal Kapazität je Spur)."""
    fd = fd or fd_standard()
    return spuren * fd.q_max


# ------------------------------------------------------------------ Profile (erfundene Daten)
def profil(rng: R.SplitMix64, qb: float, horizont_h: float = HORIZONT_H, dt_s: float = DT_S):
    """Nachfrageprofil (Fz/h je Zeitschritt) und seine Merkmale: Grundlast 0,25 bis 0,70 Q_B, ein oder zwei Gauß-Spitzen (Höhe 0,25 bis 0,95 Q_B,
    Breite 0,12 bis 0,45 h), Rauschen je 5 min (lognormal, Streuung 0,06), höchstens 1,45 Q_B. Rückgabe (lam, meta); meta['eps'] = Spitze über Q_B."""
    k_ges = int(round(horizont_h * 3600.0 / dt_s))
    t = (np.arange(k_ges) + 0.5) * dt_s / 3600.0
    l0 = 0.25 + 0.45 * rng.random()
    lam = np.full(k_ges, l0)
    n_spitzen = 1 + rng.below(2)
    c = 0.9 + 0.9 * rng.random()
    spitzen = []
    for _ in range(n_spitzen):
        a = 0.25 + 0.70 * rng.random()
        s = 0.12 + 0.33 * rng.random()
        lam = lam + a * np.exp(-0.5 * ((t - c) / s) ** 2)
        spitzen.append((c, s, a))
        c = c + 1.2 + 0.8 * rng.random()
    n_bloecke = int(math.ceil(horizont_h * 12))
    rauschen = np.array([math.exp(0.06 * rng.normal()) for _ in range(n_bloecke)])
    je_block = int(300.0 / dt_s)
    lam = np.minimum(lam * np.repeat(rauschen, je_block)[:k_ges], 1.45)
    return lam * qb, {"l0": l0, "spitzen": spitzen, "eps": float(lam.max() - 1.0)}


def rechteck(grundlast: float, spitze: float, start_h: float, dauer_h: float, horizont_h: float, dt_s: float = DT_S) -> np.ndarray:
    """Rechteckprofil: `grundlast` (Fz/h), im Zeitfenster [start, start + dauer) `spitze`; horizont_h Gesamtdauer."""
    t = (np.arange(int(round(horizont_h * 3600.0 / dt_s))) + 0.5) * dt_s / 3600.0
    return np.where((t >= start_h) & (t < start_h + dauer_h), spitze, grundlast).astype(float)


# ------------------------------------------------------------------ Abfallmodelle
class AbfallZustand:
    """Entscheidet je Zeitschritt, ob der Engpass mit der verminderten Kapazität (1 − δ) Q_B arbeitet.

    * `schwelle` (zustandslos): an, wenn Senden der Vorzelle > Q_B.
    * `hysterese`: an bei Senden > Q_B, aus erst bei Senden ≤ (1 − δ) Q_B.
    * `zwei` (zwei Kapazitäten, Nachbau der Idee von Srivastava und Geroliminis, nicht ihres Verfahrens): an, solange die Vorzelle gestaut ist (Dichte je Spur > ρ_c).
    * `zeitbegrenzt` (reine Annahme): wie `zwei`, aber höchstens `zeit_s` je Rückstau; neu erst nach Auflösung des Rückstaus."""

    def __init__(self, modus: str, zeit_s: float = ZEITBEGRENZUNG_S):
        if modus not in MODELLE:
            raise ValueError(f"unbekanntes Abfallmodell {modus!r}")
        self.modus, self.zeit_s = modus, zeit_s
        self.an = False
        self.bereit = True
        self.schritte_an = 0

    def aktualisieren(self, senden_vor: float, dichte_spur_vor: float, qb: float, kapazitaet: float, rho_c: float, dt_s: float) -> bool:
        if self.modus == "schwelle":
            self.an = senden_vor > qb * (1 + 1e-9)
        elif self.modus == "hysterese":
            self.an = senden_vor > (kapazitaet if self.an else qb) * (1 + 1e-9)
        else:
            gestaut = dichte_spur_vor > rho_c * (1 + 1e-9)
            if not gestaut:
                self.schritte_an, self.bereit, self.an = 0, True, False
            elif self.modus == "zwei":
                self.an = True
            elif self.bereit:
                self.schritte_an += 1
                self.an = self.schritte_an * dt_s <= self.zeit_s
                self.bereit = self.an
            else:
                self.an = False
        return self.an


# ------------------------------------------------------------------ CTM mit Engpass
@dataclass
class EngpassLauf:
    verzoegerung: float          # Fz·h (Zeit im System minus freie Fahrzeit, einschließlich Zugangswarteschlange)
    zugang_integral: float       # Fz·h in der vertikalen Warteschlange am Zugang
    bilanz: float                # n_ein − n_ab − n_aus − Bestand (Fz), Rundungsgröße
    rueckstau_max_zellen: int    # längste zusammenhängende gestaute Kette vor dem Engpass (Zellen mit Dichte je Spur > ρ_c)
    rueckstau_km: float
    zugang_max: float            # größte vertikale Warteschlange am Zugang (Fz)
    n_ein: float
    n_ab: float
    abfall_schritte: int         # Schritte, in denen der Abfall wirkt
    ueberlauf_schritte: int      # Schritte, in denen der Rückstau die Abfahrt erreicht (nur mit Abzweig)
    schritte: int
    dichte_min: float
    dichte_max_spur: float
    dx: float
    d_abfahrer: float = 0.0      # Verzögerung der Abfahrer (nur mit Abzweig)
    d_engpass_nutzer: float = 0.0  # Verzögerung der Engpass-Nutzer (nur mit Abzweig)
    erste_ueberlauf_schritt: int = -1
    reihe: list = field(default_factory=list)       # je Schritt (Rückstau Zellen, Zugang Fz, Abfall an, Fluss Engpass Fz/h), nur mit aufzeichnen
    dichten: list = field(default_factory=list)     # je k-tem Schritt (Zeit h, Dichte je Spur), nur mit aufzeichnen


def lauf_engpass(lam, delta: float = 0.0, modus: str = "schwelle", fd: K.Diagramm | None = None, n_zellen: int = N_ZELLEN, b0: int = B0, dt_s: float = DT_S,
                 abzweig: int | None = None, beta: float = 0.0, spuren_engpass: int = SPUREN_ENGPASS, zeit_s: float = ZEITBEGRENZUNG_S,
                 max_nachlauf: int = 20000, aufzeichnen: int = 0) -> EngpassLauf:
    """CTM mit Engpasszelle `b0` (2 Spuren, sonst 3), Zufluss lam[k] (Fz/h je Schritt) und vertikaler Warteschlange am Zugang.

    `abzweig` = j: am Zellrand j verlässt der Anteil `beta` der Fahrzeuge die Strecke (FIFO-Abzweig: F_j = min(Senden der Zelle j − 1, Empfangen der Zelle j / (1 − β)));
    ist die Zelle j gestaut, hält der Strom Abfahrer und Durchfahrer gemeinsam. `aufzeichnen` = k > 0 legt je Schritt eine Zeile in `reihe` und alle k Schritte
    die Dichten je Spur in `dichten` ab. Der Lauf endet, wenn die Nachfrage vorbei und die Strecke leer ist."""
    fd = fd or fd_standard()
    dt = dt_s / 3600.0
    dx = fd.vf * dt                      # CFL-Zahl 1
    spuren = np.full(n_zellen, float(SPUREN_VOR))
    spuren[b0] = float(spuren_engpass)
    qb = spuren_engpass * fd.q_max
    kap = (1.0 - delta) * qb
    abfall = AbfallZustand(modus, zeit_s)
    rho = np.zeros(n_zellen)
    zugang = 0.0
    fluss = np.empty(n_zellen + 1)
    k_ges = len(lam)
    mit_abzweig = abzweig is not None and beta > 0.0
    summe_strecke = summe_zugang = 0.0
    s_stromauf = s_stromab = 0.0
    n_ein = n_ab = n_aus = 0.0
    zugang_max = 0.0
    kette_max = 0
    abfall_schritte = ueberlauf = 0
    erster_ueberlauf = -1
    ergebnis_reihe, ergebnis_dichten = [], []
    k = 0
    while True:
        if k < k_ges:
            zufluss = lam[k]
        else:
            zufluss = 0.0
            if rho.sum() * dx + zugang < 1e-6 or k >= k_ges + max_nachlauf:
                break
        dichte_spur = rho / spuren
        senden = spuren * fd.senden(dichte_spur)
        empfangen = spuren * fd.empfangen(dichte_spur)
        vor = b0 - 1
        if delta > 0.0:
            an = abfall.aktualisieren(senden[vor], dichte_spur[vor], qb, kap, fd.rho_c, dt_s)
        else:
            an = False
        if an:
            senden[b0] = min(senden[b0], kap)
            empfangen[b0] = min(empfangen[b0], kap)
            abfall_schritte += 1
        fluss[1:n_zellen] = np.minimum(senden[:-1], empfangen[1:])
        fluss[0] = min(zugang / dt + zufluss, empfangen[0])
        fluss[n_zellen] = senden[n_zellen - 1]
        zu = fluss[:-1].copy()
        abgang = 0.0
        if mit_abzweig:
            fj = min(senden[abzweig - 1], empfangen[abzweig] / (1.0 - beta))
            fluss[abzweig] = fj
            zu[abzweig] = (1.0 - beta) * fj
            abgang = beta * fj
        rho = rho + dt / dx * (zu - fluss[1:])
        zugang += dt * (zufluss - fluss[0])
        if -1e-9 < zugang < 0.0:
            zugang = 0.0
        n_ein += dt * zufluss
        n_ab += dt * abgang
        n_aus += dt * fluss[n_zellen]
        summe_strecke += dt * rho.sum() * dx
        summe_zugang += dt * zugang
        if mit_abzweig:
            s_stromauf += dt * (rho[:abzweig].sum() * dx + zugang)
            s_stromab += dt * rho[abzweig:].sum() * dx
        zugang_max = max(zugang_max, zugang)
        gestaut = rho[:b0] / spuren[:b0] > fd.rho_c * 1.00001
        if gestaut[-1]:
            frei = np.flatnonzero(~gestaut)
            kette = b0 - 1 - (frei[-1] if len(frei) else -1)
        else:
            kette = 0
        kette_max = max(kette_max, kette)
        if mit_abzweig and kette > b0 - abzweig:
            ueberlauf += 1
            if erster_ueberlauf < 0:
                erster_ueberlauf = k
        if aufzeichnen:
            ergebnis_reihe.append((kette, zugang, bool(an), float(fluss[b0])))
            if k % aufzeichnen == 0:
                ergebnis_dichten.append(((k + 1) * dt, rho / spuren))
        k += 1
    bestand = rho.sum() * dx + zugang
    if mit_abzweig:
        frei_zeit = n_ein * abzweig * dt + (n_ein - n_ab) * (n_zellen - abzweig) * dt      # Abfahrer fahren nur bis zum Abzweig
    else:
        frei_zeit = n_ein * n_zellen * dt
    lauf = EngpassLauf(
        verzoegerung=summe_strecke + summe_zugang - frei_zeit, zugang_integral=summe_zugang, bilanz=n_ein - n_ab - n_aus - bestand,
        rueckstau_max_zellen=int(kette_max), rueckstau_km=kette_max * dx, zugang_max=zugang_max, n_ein=n_ein, n_ab=n_ab, abfall_schritte=abfall_schritte,
        ueberlauf_schritte=ueberlauf, schritte=k, dichte_min=float(rho.min()), dichte_max_spur=float((rho / spuren).max()), dx=dx,
        erste_ueberlauf_schritt=erster_ueberlauf, reihe=ergebnis_reihe, dichten=ergebnis_dichten)
    if mit_abzweig:
        d_stromauf = s_stromauf - n_ein * abzweig * dt
        d_stromab = s_stromab - (n_ein - n_ab) * (n_zellen - abzweig) * dt
        lauf.d_abfahrer = beta * d_stromauf                          # Anteil β des gemischten Stroms vor dem Abzweig
        lauf.d_engpass_nutzer = (1.0 - beta) * d_stromauf + d_stromab
    return lauf


# ------------------------------------------------------------------ Handrechnung: Warteschlangendiagramm (Punktwarteschlange)
@dataclass
class HandLauf:
    flaeche: float               # Fz·h: Fläche zwischen Zufluss- und Abflusskurve = Summe Warteschlange · Zeit
    warteschlange_max: float     # Fz
    warteschlange_ende: float    # Fz am Ende der Nachfrage
    zeit: np.ndarray = None      # Zeitpunkte in h (nur mit aufzeichnen)
    zufluss_kum: np.ndarray = None
    abfluss_kum: np.ndarray = None
    warteschlange: np.ndarray = None


def hand_lauf(lam, mu_nom: float, delta: float, dt_s: float = DT_S, aufzeichnen: bool = False) -> HandLauf:
    """Warteschlangendiagramm einer Punktwarteschlange. Der Abfluss ist (1 − δ) μ, solange eine Warteschlange besteht oder entsteht (Zufluss > μ),
    sonst min(Zufluss, μ). Der Zufluss ist je Schritt konstant; die Auflösung innerhalb eines Schritts wird exakt als Dreieck gerechnet
    (Fläche = ½ · Warteschlange · Zeit bis zum Leerwerden, in Stunden, nicht mit Δt multipliziert)."""
    dt = dt_s / 3600.0
    mu_abfall = (1.0 - delta) * mu_nom
    q = flaeche = q_max = q_ende = 0.0
    zeit, a_kum, d_kum, qs = [0.0], [0.0], [0.0], [0.0]
    a = d = 0.0
    k_ges = len(lam)
    k = 0
    while True:
        l = lam[k] if k < k_ges else 0.0
        if k == k_ges:
            q_ende = q
        if k >= k_ges and q <= 1e-12:
            break
        aus = mu_abfall if (q > 1e-12 or l > mu_nom * (1 + 1e-12)) else min(l, mu_nom)
        q_neu = q + (l - aus) * dt
        if q_neu < 0.0:
            anteil = q / (aus - l)                                  # Stunden bis zum Leerwerden
            flaeche += 0.5 * q * anteil
            a += l * anteil
            d += aus * anteil
            q_neu = 0.0
            t_neu = zeit[-1] + anteil
            if aufzeichnen:
                zeit.append(t_neu); a_kum.append(a); d_kum.append(d); qs.append(0.0)
            # Rest des Schritts: Abfluss gleich Zufluss
            rest = dt - anteil
            a += l * rest
            d += l * rest
            if aufzeichnen:
                zeit.append(zeit[-1] + rest); a_kum.append(a); d_kum.append(d); qs.append(0.0)
        else:
            flaeche += 0.5 * (q + q_neu) * dt
            a += l * dt
            d += aus * dt
            if aufzeichnen:
                zeit.append(zeit[-1] + dt); a_kum.append(a); d_kum.append(d); qs.append(q_neu)
        q = q_neu
        q_max = max(q_max, q)
        k += 1
        if k > 5_000_000:
            break
    if aufzeichnen:
        return HandLauf(flaeche, q_max, q_ende, np.array(zeit), np.array(a_kum), np.array(d_kum), np.array(qs))
    return HandLauf(flaeche, q_max, q_ende)


def hand_verzoegerung(lam, mu_nom: float, delta: float, dt_s: float = DT_S) -> float:
    return hand_lauf(lam, mu_nom, delta, dt_s).flaeche


# ------------------------------------------------------------------ geschlossene Formeln (Rechteckprofil)
def rueckstaudichte(mu: float, fd: K.Diagramm | None = None, spuren: int = SPUREN_VOR) -> float:
    """Dichte im Rückstau auf `spuren` Spuren, der den Abfluss μ liefert: q = w (spuren · ρ_j − ρ) ⇒ ρ_q = spuren · ρ_j − μ / w (Fz/km, gesamt)."""
    fd = fd or fd_standard()
    return spuren * fd.rho_j - mu / fd.w


def frontgeschwindigkeit(mu: float, q_zu: float, fd: K.Diagramm | None = None, spuren: int = SPUREN_VOR) -> float:
    """Rankine-Hugoniot-Geschwindigkeit der Rückstaufront in km/h: (μ − q_zu) / (ρ_q − q_zu / v_f); negativ = gegen die Fahrtrichtung."""
    fd = fd or fd_standard()
    return (mu - q_zu) / (rueckstaudichte(mu, fd, spuren) - q_zu / fd.vf)


def flaeche_rechteck(l0: float, l1: float, dauer_h: float, mu: float) -> float:
    """Fläche des Warteschlangendiagramms (Fz·h) für Grundlast l0, Spitze l1 über `dauer_h` und Abfluss μ, wenn die Grundlast bis zum Abbau anhält:
    V = ½ T² (l1 − μ)(l1 − l0) / (μ − l0)."""
    return 0.5 * dauer_h**2 * (l1 - mu) * (l1 - l0) / (mu - l0)


def warteschlange_nach_spitze(l1: float, dauer_h: float, mu: float) -> float:
    """Fahrzeuge in der Warteschlange am Ende der Spitze: (l1 − μ) T."""
    return (l1 - mu) * dauer_h


def abbauzeit(l0: float, mu: float, q_max: float) -> float:
    """Stunden bis zum Leerwerden nach dem Ende der Spitze: Q_max / (μ − l0)."""
    return q_max / (mu - l0)


def vielfaches_formel(eps: float, delta: float, grundlast: float) -> float:
    """Vielfaches der Verzögerung mit Abfall gegenüber ohne Abfall (Rechteckspitze, Grundlast l in Anteilen von Q_B, bis zum Abbau):
    (ε + δ) / ε · (1 − l) / (1 − l − δ). Unabhängig von der Dauer T; gilt nur, wenn die Grundlast bis zum Abbau anhält."""
    return (eps + delta) / eps * (1.0 - grundlast) / (1.0 - grundlast - delta)


def horizont_rechteck(grundlast: float, eps: float, dauer_h: float, delta: float, start_h: float = 0.5, rest_h: float = 0.25) -> float:
    """Horizont (h) für ein Rechteckprofil, in dem die Grundlast bis zum Abbau der Warteschlange anhält: Start + Dauer + Abbauzeit mit Abfall + Rest."""
    q1, mu = 1.0 + eps, 1.0 - delta
    if q1 <= 1.0:
        return start_h + dauer_h + rest_h
    stau = (q1 - mu) * dauer_h
    return start_h + dauer_h + stau / (mu - grundlast) + rest_h


def rechteck_profil_qb(grundlast: float, eps: float, dauer_h: float, delta: float, qb: float, start_h: float = 0.5, dt_s: float = DT_S) -> np.ndarray:
    """Rechteckprofil in Fz/h mit Horizont nach `horizont_rechteck`."""
    h = horizont_rechteck(grundlast, eps, dauer_h, delta, start_h)
    return rechteck(grundlast * qb, (1.0 + eps) * qb, start_h, dauer_h, h, dt_s)


# ------------------------------------------------------------------ Kennzahlen über Profile
def spitzenueberlast(lam, qb: float) -> float:
    """ε = größte Nachfrage über Q_B, geteilt durch Q_B (negativ: Nachfrage immer unter Q_B)."""
    return float(np.max(lam) / qb - 1.0)
