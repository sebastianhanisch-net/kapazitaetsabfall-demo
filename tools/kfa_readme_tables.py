"""Erzeugt die Messtabellen der README aus `data/kfa_*.json` (eine Quelle: `tests/test_claims.py` baut dieselben Zeilen und sucht sie in der README).

Aufruf (Test-venv, aus dem Demo-Ordner): python tools/kfa_readme_tables.py [Name]   druckt eine Tabelle oder alle."""

import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import kfa_constants as C  # noqa: E402
import kfa_engpass as EN  # noqa: E402
import kfa_evaluation as E  # noqa: E402
import kfa_messreihen as M  # noqa: E402
from kfa_evaluation import dez, prozent, tsd, vz  # noqa: E402

SAETZE = {"a": "A", "b": "B"}
BEREICH_NAMEN = {"alle": "alle überlasteten Profile", "klein": "ε ≤ 0,10", "mittel": "0,10 < ε ≤ 0,25", "gross": "ε > 0,25"}


def tabelle_aus_spalten(spalten: dict) -> list:
    namen = list(spalten)
    zeilen = ["| " + " | ".join(namen) + " |", "|" + "---|" * len(namen)]
    for i in range(len(spalten[namen[0]])):
        zeilen.append("| " + " | ".join(str(spalten[n][i]) for n in namen) + " |")
    return zeilen


def handrechnung():
    """Das Handbeispiel (Grundlast 3000, Spitze 6500 Fz/h über 30 min, Q_B = 5000): ohne Abfall und mit 10 %."""
    qb = EN.q_engpass()
    zeilen = ["| Größe | ohne Abfall | Abfall 10 % |", "|---|---|---|"]
    mu = {0: qb, 10: 0.9 * qb}
    q = {k: EN.warteschlange_nach_spitze(6500.0, 0.5, m) for k, m in mu.items()}
    s = {k: EN.frontgeschwindigkeit(m, 6500.0) for k, m in mu.items()}
    v = {k: EN.flaeche_rechteck(3000.0, 6500.0, 0.5, m) for k, m in mu.items()}
    ab = {k: EN.abbauzeit(3000.0, m, q[k]) * 60.0 for k, m in mu.items()}
    zeilen.append(f"| Abfluss bei Warteschlange (Fz/h) | {tsd(mu[0])} | {tsd(mu[10])} |")
    zeilen.append(f"| Warteschlange am Ende der Spitze (Fz) | {tsd(q[0])} | {tsd(q[10])} |")
    zeilen.append(f"| Rückstaufront (km/h) | {dez(s[0], 2)} | {dez(s[10], 2)} |")
    zeilen.append(f"| Länge des Rückstaus nach 30 min (km) | {dez(abs(s[0]) * 0.5, 2)} | {dez(abs(s[10]) * 0.5, 2)} |")
    zeilen.append(f"| Abbau danach (min) | {dez(ab[0], 1)} | {dez(ab[10], 1)} |")
    zeilen.append(f"| Verzögerung (Fz·h) | {dez(v[0], 3)} | {dez(v[10], 2)} |")
    zeilen.append(f"| Vielfaches gegen ohne Abfall | 1 | {dez(v[10] / v[0], 3)} |")
    return zeilen


def abweichung():
    zeilen = ["| Profilsatz | Abfall δ | Paare (Hand ≥ 1 Fz·h) | Median (CTM − Hand) / Hand | 90 %-Quantil des Betrags | größter Betrag |", "|---|---|---|---|---|---|"]
    for name in ("a", "b"):
        for d in M.DELTAS:
            z = M.abweichung_zeile(name, d, 1.0)
            zeilen.append(f"| {SAETZE[name]} | {prozent(d, 0)} | {z['n']} | {vz(z['median'], 3)} | {prozent(z['q90_betrag'], 2)} | {prozent(z['betrag_max'], 1)} |")
    return zeilen


def ueber_drei():
    zeilen = ["| Profilsatz | Schwelle für die Hand-Fläche | Paare | davon über 3 % | größter Betrag |", "|---|---|---|---|---|"]
    for name in ("a", "b"):
        for hand_min in (1.0, 10.0):
            p = M.paare_ueber(name, hand_min)
            zeilen.append(f"| {SAETZE[name]} | ≥ {dez(hand_min, 0)} Fz·h | {p['paare']} | {p['ueber']} | {prozent(p['betrag_max'], 1)} |")
    return zeilen


def konvergenz():
    zeilen = ["| Zellen N | Zellenlänge (km) | Paare (60 Profile mal 3 Abfallwerte 5, 10, 15 %, Hand ≥ 1 Fz·h) | Median des Betrags | größter Betrag |", "|---|---|---|---|---|"]
    for n in (36, 72):
        z = M.konvergenz_zeile(n)
        zeilen.append(f"| {n} | {dez(20.0 / n, 3)} | {z['n']} | {prozent(z['median'], 2)} | {prozent(z['max'], 1)} |")
    return zeilen


def vielfaches():
    zeilen = ["| Bereich der Überlast | Abfall δ | Satz A: Median (Standardfehler), Profile | Satz B: Median (Standardfehler), Profile |", "|---|---|---|---|"]
    for bereich in ("alle", "klein", "mittel", "gross"):
        for d in (0.05, 0.10, 0.15):
            za, zb = M.vielfaches_zeile("a", d, bereich), M.vielfaches_zeile("b", d, bereich)
            zeilen.append(f"| {BEREICH_NAMEN[bereich]} | {prozent(d, 0)} | {dez(za['median'], 2)} ({dez(za['se'], 2)}), {za['n']} | {dez(zb['median'], 2)} ({dez(zb['se'], 2)}), {zb['n']} |")
    return zeilen


def formel():
    spalten = {"ε": [], **{f"δ = {d} %": [] for d in C.DELTAS_TABELLE}}
    for z in E.formel_tabelle(60):
        spalten["ε"].append(f"{z['eps']} %")
        for d, w in zip(C.DELTAS_TABELLE, z["werte"]):
            spalten[f"δ = {d} %"].append(dez(w, 2))
    return tabelle_aus_spalten(spalten)


def modelle():
    zeilen = ["| Abfallmodell | Abfall δ | Median des Vielfachen (Standardfehler) | Paarverhältnis zur Schwelle: Median, kleinstes | Profile mit Abweichung über 3 % von der Hand (von n mit Hand ≥ 10 Fz·h) |", "|---|---|---|---|---|"]
    for m in ("schwelle", "hysterese", "zwei", "zeitbegrenzt"):
        for d in (0.05, 0.10, 0.15):
            z, p, h = M.modell_zeile(m, d), M.modell_paar(m, d), M.modell_gegen_hand(m, d)
            zeilen.append(f"| {m} | {prozent(d, 0)} | {dez(z['median'], 2)} ({dez(z['se'], 2)}) | {dez(p['median'], 3)}, {dez(p['min'], 2)} | {h['ueber_3']} von {h['n']} |")
    return zeilen


def horizont():
    return tabelle_aus_spalten(E.horizont_tabelle())


def rueckstau():
    return tabelle_aus_spalten(E.rueckstau_tabelle())


def mikro():
    return tabelle_aus_spalten(E.mikro_dataframe())


def greenshields():
    zeilen = ["| Abfall δ | Profile (Hand ≥ 10 Fz·h) | roh: Median (CTM − Hand) / Hand | nach Abzug der Verlangsamung: Median | nach Abzug: größter Betrag |", "|---|---|---|---|---|"]
    for d in (0.0, 0.10):
        z = M.greenshields_zeile(d)
        zeilen.append(f"| {prozent(d, 0)} | {z['n']} | {vz(z['roh_median'], 0)} | {vz(z['netto_median'], 1)} | {prozent(z['netto_betrag_max'], 0)} |")
    return zeilen


def kleine_warteschlangen():
    z = E.kleine_warteschlangen()
    zeilen = ["| Verfahren | Verzögerung (Fz·h) |", "|---|---|"]
    for name, titel in (("hand", "Handrechnung"), ("schwelle", "CTM, Schwelle"), ("zwei", "CTM, zwei Kapazitäten"), ("zeitbegrenzt", "CTM, zeitbegrenzt")):
        zeilen.append(f"| {titel} | {dez(z[name], 1)} |")
    return zeilen


def saetze() -> dict:
    """Sätze mit Zahlen für README (und Test): jede Zahl kommt aus den Auswertungsfunktionen über `data/`."""
    pa, pb = M.paare_ueber("a", 1.0), M.paare_ueber("b", 1.0)
    pa10, pb10 = M.paare_ueber("a", 10.0), M.paare_ueber("b", 10.0)
    aus = M.ausreisser_klein()
    k36, k72 = M.konvergenz_zeile(36), M.konvergenz_zeile(72)
    unterschiede = {b: max(abs(M.vielfaches_zeile("a", d, b)["median"] - M.vielfaches_zeile("b", d, b)["median"]) for d in (0.05, 0.10, 0.15)) for b in ("alle", "klein", "mittel", "gross")}
    za, zb = M.vielfaches_zeile("a", 0.15, "klein"), M.vielfaches_zeile("b", 0.15, "klein")
    h = {t: M.rechteck_fall(0.40, t)["delta"]["0.1"] for t in (60, 120)}
    r = {D: M.rueckstau_zeile(D) for D in M.STAURAEUME}
    fehler = M.rueckstau_rechenfehler()
    vorher = {D: M.rueckstau_vorhersage(D) for D in M.STAURAEUME}
    ab_v, ab_o = M.mikro_abfall_abfluss("vergleich", "zeitluecke"), M.mikro_abfall_abfluss("original", "zeitluecke")
    gleich = {d: M.modell_gleiche_verzoegerung("hysterese", d / 100.0) for d in C.DELTAS_TABELLE}
    paare_zwei = {d: M.modell_paar("zwei", d / 100.0) for d in C.DELTAS_TABELLE}
    ueber_zwei = {d: M.modell_gegen_hand("zwei", d / 100.0) for d in C.DELTAS_TABELLE}
    return {
        "a2": (f"Das vorab gesetzte Kriterium A2 („alle Paare mit Hand ≥ 1 Fz·h unter 3 %“) ist verfehlt: {pa['ueber']} von {pa['paare']} Paaren in Satz A und {pb['ueber']} von {pb['paare']} in Satz B "
               f"liegen darüber, im größten Fall {prozent(max(pa['betrag_max'], pb['betrag_max']), 1)} (Satz A: {prozent(pa['betrag_max'], 1)}, Satz B: {prozent(pb['betrag_max'], 1)}). Auch die gelockerte Fassung „99 % der Paare unter 3 %“ ist verfehlt "
               f"({prozent(pa['ueber'] / pa['paare'], 1)} bzw. {prozent(pb['ueber'] / pb['paare'], 1)} darüber). Mit der Schwelle Hand ≥ 10 Fz·h sind es {pa10['ueber']} von {pa10['paare']} und "
               f"{pb10['ueber']} von {pb10['paare']} ({prozent(pa10['ueber'] / pa10['paare'], 1)} bzw. {prozent(pb10['ueber'] / pb10['paare'], 1)}); auch das verfehlt die 99 %."),
        "ausreisser": (f"Alle {aus['paare']} Paare über 3 % (beide Sätze, Hand ≥ 1 Fz·h) haben eine größte Hand-Warteschlange von höchstens {dez(aus['queue_max'], 0)} Fz, {aus['unter_100']} von ihnen unter 100 Fz; "
                       f"in {aus['ctm_ueber_hand']} von {aus['paare']} liegt das CTM über der Handrechnung. Gegenzählung: Von den {aus['klein_paare']} Paaren mit Abfall und einer Warteschlange unter 100 Fz "
                       f"sind {aus['klein_ueber']} über 3 %. Dass die Zellenlänge von 0,278 km die alleinige Ursache ist, ist damit nur gezählt, nicht getrennt gemessen; "
                       f"dass sie Mitursache ist, legt die Konvergenzreihe nahe (feinere Zellen: kleinerer Median und kleinerer größter Betrag), ohne den Anteil zu trennen."),
        "konvergenz": (f"Bei halbierter Zellenlänge (N = 36 gegen 72) sinkt der Median des Betrags von {prozent(k36['median'], 2)} auf {prozent(k72['median'], 2)} (Faktor {dez(k36['median'] / k72['median'], 2)}, "
                       f"gebildet aus den ungerundeten Medianen; zwei Zellenlängen, daher nur grob „Ordnung 1“), der größte Betrag von {prozent(k36['max'], 1)} auf {prozent(k72['max'], 1)}."),
        "streuung": (f"Die Mediane der beiden Profilsätze liegen in den Bereichen alle, mittlere und große Überlast höchstens {dez(max(unterschiede['alle'], unterschiede['mittel'], unterschiede['gross']), 2)} auseinander; "
                     f"bei ε ≤ 0,10 mit nur {za['n']} und {zb['n']} Profilen sind es bis {dez(unterschiede['klein'], 1)} (Abfall 15 %: {dez(za['median'], 1)} gegen {dez(zb['median'], 1)})."),
        "falle": E.falle_schlagzeile(),
        "hysterese": "Hysterese (nur im Test): " + E.hysterese_satz() + ".",
        "zeitbegrenzt": E.verdict_modelle(10)[1],
        "zwei": (f"Zwei Kapazitäten hat im Paar mit der Schwelle eine kleinere Verzögerung, weil der Abfall dort nur bei gestauter Vorzelle gilt (Modellannahme): im Median {dez(paare_zwei[5]['median'], 3)}, {dez(paare_zwei[10]['median'], 3)} und {dez(paare_zwei[15]['median'], 3)} "
                 f"(Abfall 5, 10, 15 %), kleinstes Verhältnis {dez(paare_zwei[15]['min'], 2)} bis {dez(paare_zwei[5]['min'], 2)}; von der Handformel weicht es in {ueber_zwei[5]['ueber_3']} von {ueber_zwei[5]['n']}, "
                 f"{ueber_zwei[10]['ueber_3']} von {ueber_zwei[10]['n']} und {ueber_zwei[15]['ueber_3']} von {ueber_zwei[15]['n']} Profilen um mehr als 3 % ab."),
        "horizont": (f"Bei einer Spitze von 120 Minuten liegt das gemessene Vielfache mit Nachfrage bis eine Stunde nach der Spitze bei {dez(h[120]['kurz']['schwelle'], 3)}, mit Grundlast bis zum Abbau bei {dez(h[120]['lang']['schwelle'], 3)} "
                     f"(Formel {dez(h[120]['formel'], 3)}); dieselbe Strecke von 20 km, also hängt die Abweichung am Messhorizont und nicht an der Streckenlänge. "
                     f"Der längste Rückstau im CTM reicht bei einer Spitze von 60 Minuten über {E.rueckstau_rechteck(60)['zellen']} der {EN.B0} Zellen vor dem Engpass, bei 120 Minuten über alle {EN.B0} "
                     f"({dez(E.rueckstau_rechteck(120)['km'], 1)} km), und am Zugang wächst die Warteschlange dann bis {tsd(E.rueckstau_rechteck(120)['zugang_max'])} Fz; auch dann trifft das CTM die Formel, "
                     f"solange die Grundlast bis zum Abbau anhält; die Zugangswarteschlange ist in der Verzögerung enthalten."),
        "eps_median": ("Median der Überlast ε je Bereich (überlastete Profile, Satz A / Satz B): "
                       + "; ".join(f"{BEREICH_NAMEN[b]}: {dez(M.eps_median('a', b)['median'], 3)} / {dez(M.eps_median('b', b)['median'], 3)}" for b in ("klein", "mittel", "gross", "alle"))
                       + ". Zum Vergleich gibt die Formel (Grundlast 60 %, Abfall 5 %) beim Median von ε in den drei Bereichen "
                       + ", ".join(dez(EN.vielfaches_formel(M.eps_median("a", b)["median"], 0.05, 0.6), 2) for b in ("klein", "mittel", "gross"))
                       + ", gemessen sind (Satz A) "
                       + ", ".join(dez(M.vielfaches_zeile("a", 0.05, b)["median"], 2) for b in ("klein", "mittel", "gross"))
                       + ". Der Median von ε allein erklärt den Abstand zwischen der Formel-Tabelle und der Messung also nicht; die Spitzen der Profile sind Gauß-Kurven und keine Rechtecke, "
                       "die Grundlast der Profile liegt zwischen 0,25 und 0,70 Q_B, und die Ursache des Abstands ist nicht getrennt gemessen."),
        "rueckstau": (f"Die Verzögerung der Engpass-Nutzer ist für alle fünf Stauräume dieselbe ({tsd(r[40]['nutzer'])} Fz·h), auch dort, wo der Rückstau die Abfahrt nie erreicht: das folgt aus der Bauweise des Abzweigs "
                      f"und ist kein Test einer Hypothese. Gemessen sind nur die Zählungen der Tabelle; die Abfahrer verlieren {tsd(r[5]['abfahrer'])} Fz·h bei 5 Zellen und {tsd(r[2]['abfahrer'])} Fz·h bei 2 Zellen."),
        "rechenfehler": (f"Rechenfehler-Beispiel: Die Handformel mit der Gesamtnachfrage statt der der Engpass-Nutzer gibt {tsd(fehler['hand_gesamt'])} Fz·h gegen {tsd(fehler['ctm_min'])} bis {tsd(fehler['ctm_max'])} Fz·h Gesamtverzögerung im CTM "
                         f"(Engpass-Nutzer plus Abfahrer, je nach Stauraum; das {dez(fehler['faktor_min'], 1)}- bis {dez(fehler['faktor_max'], 1)}-fache, Summen über alle 120 Profile); "
                         "das zeigt nur, dass eine falsche Formel falsch ist."),
        "vorhersage": ("Die Vorhersage „Rückstaulänge der Handrechnung größer als der Stauraum“ übertreibt und übersieht keinen Fall: nur CTM = "
                       f"{sum(v['nur_ctm'] for v in vorher.values())} in allen fünf Stauräumen zusammen, nur Vorhersage = {sum(v['nur_vorhersage'] for v in vorher.values())}."),
        "mikro": E.verdict_mikro()[1],
        "mikro_faktor": (f"Der aus dem Abfluss gemessene Abfall des Originalsatzes ist das {dez(ab_o['mittel'] / ab_v['mittel'], 1)}-fache des Vergleichssatzes (aus den ungerundeten Mittelwerten; Kriterium vorab: mindestens das Doppelte, erfüllt); "
                         f"das auf die Verzögerung kalibrierte δ = {dez(M.mikro_zeilen('original', 'zeitluecke')[-1]['delta'], 2)} ist etwa halb so groß wie der Abflusswert {prozent(ab_o['mittel'], 1)}."),
        "greenshields": (f"Mit Greenshields statt des Dreiecks ist die rohe Abweichung {vz(M.greenshields_zeile(0.0)['roh_median'], 0)} (Abfall 0) bzw. {vz(M.greenshields_zeile(0.10)['roh_median'], 0)} (Abfall 10 %), "
                         f"weil freie Fahrt bei hoher Dichte langsamer als v_f ist; nach Abzug der Verlangsamung ohne Engpass bleiben im Median {vz(M.greenshields_zeile(0.0)['netto_median'], 1)} und "
                         f"{vz(M.greenshields_zeile(0.10)['netto_median'], 1)}, im größten Betrag {prozent(M.greenshields_zeile(0.0)['netto_betrag_max'], 0)} und {prozent(M.greenshields_zeile(0.10)['netto_betrag_max'], 0)}."),
    }


TABELLEN = {
    "handrechnung": handrechnung, "abweichung": abweichung, "ueber_drei": ueber_drei, "konvergenz": konvergenz, "vielfaches": vielfaches, "formel": formel,
    "modelle": modelle, "horizont": horizont, "rueckstau": rueckstau, "mikro": mikro, "greenshields": greenshields, "kleine_warteschlangen": kleine_warteschlangen,
}


if __name__ == "__main__":
    if sys.argv[1:] == ["saetze"]:
        for k, v in saetze().items():
            print(f"[{k}] {v}\n")
        sys.exit(0)
    namen = sys.argv[1:] or list(TABELLEN)
    for n in namen:
        print(f"### {n}")
        print("\n".join(TABELLEN[n]()))
        print()
