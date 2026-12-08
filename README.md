# Engpass und Kapazitätsabfall – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-kapazitaetsabfall-demo.streamlit.app/)**

Zweites Stück der Linie **Verkehrsfluss** in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Vehikel ist eine Strecke mit **einem Engpass** (3 Spuren verengen sich auf 2), den eine Nachfragespitze überlastet; Aufgabe: die **Verzögerung** in Fahrzeugstunden zweimal rechnen, von Hand am **Warteschlangendiagramm** (Fläche zwischen Zufluss- und Abflusskurve) und im **Zelltransmissionsmodell** (englisch Cell Transmission Model, CTM), und messen, was ein **Kapazitätsabfall** (englisch capacity drop: der Engpass lässt, solange er eine Warteschlange abarbeitet, weniger Fahrzeuge durch) daran ändert. Der Abfall ist hier eine **Annahme**, keine Messung. Alle Zahlen sind Annahmen und erfundene Daten eines Lehrmodells, keine Verkehrsplanung und keine Beratung. Verwandt in derselben Linie sind zelltransmission-demo (der CTM-Kern, von dort kopiert), auffahrt-dosierung-demo (Zuflussregelung), stringstabilitaet-demo (IDM-Parameter und Stabilität) und nagel-schreckenberg-demo (Zellularautomat mit Zufallsbremsung auf einem Ring; hier nur zur Abgrenzung genannt, denn die Rechenzellen des CTM sind keine Zellularautomaten); sie sind hier nur benannt, nicht verlinkt.

## Warum dieses Problem

Eine Spitze, die den Engpass kurz überlastet, kostet Zeit weit über ihre Dauer hinaus, weil die Warteschlange erst abgebaut werden muss. Lehrtexte rechnen das mit einem Dreieck im Warteschlangendiagramm; ein Kapazitätsabfall macht den Abbau langsamer und die Fläche größer. Die Demo misst, wie gut die Handrechnung zum CTM passt, um das Wievielfache der Abfall die Verzögerung steigert (die Antwort hängt an der Überlast und am Modell des Abfalls, nicht an einer einzelnen Zahl) und was ein Rückstau auf der Zufahrt kostet.

## Kernfrage

**Wie weit reicht die Handrechnung am Warteschlangendiagramm, und was ändert ein Kapazitätsabfall?** Drei Teilfragen, jede mit ihren Bedingungen im selben Satz (die Antworten stehen unverändert in der App):

1. **Wie genau ist die Handrechnung am Warteschlangendiagramm gegenüber dem CTM?** Im Median weicht das CTM um +0,001 % (Abfall 0) bis +0,48 % (Abfall 15 %) von der Handrechnung ab (Profilsatz A). In 27 von 695 Paaren (Satz B: 20 von 734) sind es über 3 %; der größte Betrag ist 10,3 % in Satz A und 16,2 % in Satz B (ein Paar ist ein Profil bei einem Abfall von 0, 5, 10 oder 15 % mit Hand-Fläche von mindestens 1 Fz·h). Alle 47 Paare beider Sätze haben eine größte Hand-Warteschlange von höchstens 188 Fz.
2. **Um das Wievielfache steigt die Verzögerung durch den Abfall?** Das hängt an Überlast und Modell: bei Abfall 5 % (Profilsatz A, CTM, Modell Schwelle) ist die Verzögerung im Median das 1,60-fache über alle überlasteten Profile, bei ε ≤ 0,10 das 3,7-fache und bei ε > 0,25 das 1,5-fache (jeweils derselbe Abfall von 5 % und derselbe Profilsatz).
3. **Was kostet ein Rückstau auf der Zufahrt?** Im FIFO-Modell nichts bei den Engpass-Nutzern (das ergibt sich aus der Bauweise des Abzweigs, ist nicht gemessen), aber bei kurzem Stauraum den Abfahrern: bei 5 Zellen (1,39 km; Anteil der Abfahrer 20 %, Abfall 10 %, Modell Schwelle) erreicht der Rückstau die Abfahrt in 24 von 120 Profilen; die Abfahrer verlieren zusammen 656 Fz·h gegen 8148 Fz·h der Engpass-Nutzer.

Dazu drei Experimente (Warteschlangendiagramm gegen CTM; Vielfaches und Abfallmodell; Rückstau auf die Zufahrt) und ein Absatz mit eingefrorenen Zahlen (Einzelfahrzeuge im Intelligent Driver Model gegen das CTM).

## Modell

* **Einheiten:** km, h, Fz/h, Fz/km; Verzögerung in Fz·h (1 Fz·h = 3600 Fz·s). **Dreieck** je Spur mit v_f = 100 km/h, w = 20 km/h, ρ_j = 150 Fz/km, also ρ_c = 25 Fz/km und 2500 Fz/h je Spur (Annahme, wie in Stück 1). **3 Spuren** vor und hinter dem Engpass, **2 Spuren** im Engpass: Q_B = 5000 Fz/h.
* **Strecke:** 20 km in 72 Zellen zu 0,278 km, Zeitschritt Δt = 10 s, CFL-Zahl 1; die Engpasszelle ist Zelle 66. Am Zugang wartet, was nicht hineinpasst (vertikale Warteschlange); sie ist in der Verzögerung enthalten. **Anfangszustand:** leere Strecke und leere Zugangswarteschlange. **Ränder:** in die erste Zelle fließt, was am Zugang wartet und ankommt, höchstens aber ihr Empfangen; am Streckenende fließt es frei ab (keine Rückwirkung von hinten). **Länge des Laufs:** über das Ende des Profils hinaus mit Zufluss 0, bis Strecke und Zugangswarteschlange praktisch leer sind (Sicherheitsgrenze 20 000 Zeitschritte nach dem Profilende); die Handrechnung läuft ebenso, bis die Warteschlange leer ist.
* **Kapazitätsabfall** (Annahme): Arbeitet der Engpass eine Warteschlange ab, ist sein Abfluss (1 − δ) Q_B mit δ = 0 bis 15 %. In der Literatur stehen je Stelle etwa 3 bis 18 % (so die Einleitung von Han u. a.); an einer Stelle schwankt er im Zeitverlauf (Chung u. a. 2007, bei Han u. a. zitiert); einen festen Wert gibt es nicht. Fundstellen und Lesestufen: Abschnitt „Literatur und Lesestufen“.
* **Zähleinheit der Verzögerung:** Handrechnung = Fläche zwischen Zufluss- und Abflusskurve (Punktwarteschlange); CTM = Zeit im System minus freie Fahrzeit, einschließlich der Warteschlange am Zugang.
* **Handformel:** für eine Rechteckspitze q₁ über die Dauer T auf Grundlast q₀ ist die Warteschlange am Ende Q_max = (q₁ − μ) T mit μ = (1 − δ) Q_B, die Fläche V = ½ T² (q₁ − μ)(q₁ − q₀)/(μ − q₀). Mit Grundlast l·Q_B und Überlast ε (q₁ = (1 + ε) Q_B) ist das Vielfaches gegen δ = 0 gleich (ε + δ)/ε · (1 − l)/(1 − l − δ), unabhängig von T, **wenn die Grundlast bis zum Abbau der Warteschlange anhält**. Die Rückstaufront läuft nach Rankine-Hugoniot mit s = (μ − q₁)/(ρ_q − q₁/v_f) und ρ_q = 3 ρ_j − μ/w.
* **Vier Abfallmodelle** im CTM (Engpasszelle 66, Vorzelle 65): **Schwelle** (zustandslos: Abfall, wenn das Senden der Vorzelle über Q_B liegt), **Hysterese** (nur im Test: aus erst bei Senden ≤ (1 − δ) Q_B), **zwei Kapazitäten** (Abfall, solange die Vorzelle gestaut ist, das heißt ihre Dichte je Spur über ρ_c liegt; ein Nachbau der Idee von Srivastava und Geroliminis, nicht ihres Verfahrens) und **zeitbegrenzt** (reine Annahme: Abfall höchstens 15 Minuten je Rückstau).
* **Rückstau auf die Zufahrt:** FIFO-Abzweig D Zellen vor dem Engpass, der Anteil β fährt ab; Fluss F = min(Senden der Vorzelle, Empfangen/(1 − β)). Gezählt werden Engpass-Nutzer (Handformel mit (1 − β) λ) und Abfahrer getrennt. Das ist eine **Konstruktion** mit Rechenprobe, kein Test einer Hypothese.
* **Mikro gegen Makro:** Einzelfahrzeuge im Intelligent Driver Model (IDM) auf 10 km mit einem Engpass von 0,6 bis 1,4 km, gegen ein CTM mit dem aus demselben IDM abgeleiteten Gleichgewichts-Diagramm (anderes Diagramm als das Dreieck).
* Formeln und Symbole stehen im 📐-Expander der App.

## Methodik

* **Profile:** ein eigener Generator mit erfundenen Daten, alle Größen gleichverteilt im genannten Bereich: Grundlast 0,25 bis 0,70 Q_B, ein oder zwei Gauß-Spitzen (gleich wahrscheinlich; Höhe 0,25 bis 0,95 Q_B; „Breite“ 0,12 bis 0,45 h ist die Standardabweichung der Gauß-Kurve; die erste Spitze liegt bei 0,9 bis 1,8 h, die zweite 1,2 bis 2,0 h nach der ersten), Rauschen je 5 Minuten (jeder Block mit einem lognormalen Faktor, Streuung 0,06), höchstens 1,45 Q_B (gekappt), Horizont 5 Stunden. **Überlast ε eines Profils** = größte Nachfrage des Profils (nach Rauschen und Kappung) geteilt durch Q_B, minus 1; bei einer Rechteckspitze ist es ihre Höhe über Q_B. Zwei Sätze zu je 240 Profilen mit verschiedenen Zufalls-Seeds (A, B), 150 Profile für den Modellvergleich, 120 für den Rückstau, 60 für Konvergenz und Greenshields. Alle Zahlen sind über **diesen Generator** gemessen.
* **Handrechnung gegen CTM:** je Profil und Abfall 0, 5, 10, 15 % die Abweichung (CTM − Hand)/Hand, nur Paare mit Hand-Fläche ≥ 1 Fz·h. Kriterium A2 vorab im Kopf von `tools/kfa_make_tables.py`: alle Paare unter 3 %.
* **Vielfaches:** Verzögerung mit Abfall durch Verzögerung ohne Abfall je Profil, beide im CTM mit dem Modell Schwelle gerechnet (Zeit im System minus freie Fahrzeit, einschließlich Zugangswarteschlange; `kfa_messreihen.vielfaches`), nur überlastete Profile (Verzögerung ohne Abfall ≥ 1 Fz·h), Median mit Standardfehler per Bootstrap (400 Ziehungen, SplitMix64). Bereiche der Überlast ε: ≤ 0,10, bis 0,25, darüber.
* **Rechteckspitzen** (Grundlast 0,6 Q_B) prüfen die Formel und ihre Grenze: „Nachfrage endet eine Stunde nach der Spitze“ heißt, die Grundlast läuft nach dem Ende der Spitze noch eine Stunde, danach ist der Zufluss 0 und die Rechnung läuft, bis die Strecke leer ist; „Grundlast bis zum Abbau“ heißt, das Profil reicht bis zum Ende des Abbaus der Warteschlange (mit Abfall) und 15 Minuten darüber hinaus.
* **Rückstau:** 120 Profile, β = 20 %, Abfall 10 %, Stauräume D = 40, 20, 10, 5, 2 Zellen; die Vorhersage „Hand-Rückstaulänge größer als D“ wird gegen das CTM gezählt.
* **Mikro:** je Zelle (zwei Parametersätze mal zwei Arten des Engpasses: Zeitlücke, Wunschgeschwindigkeit) 20 Profile zur Kalibrierung und 20 zur Bewertung mit getrennten Zufalls-Seeds; kalibriert wird der Abfall einmal am Abfluss und einmal an der Verzögerung (Raster 0 bis 0,15). **Abfall aus dem Abfluss:** δ = 1 − Abfluss/Kapazität des Engpasses (aus dem Gleichgewichts-Diagramm); der Abfluss ist die Zahl der Fahrzeuge, die an einem Messquerschnitt 300 m hinter dem Engpass zwischen dem ersten und dem letzten Zeitpunkt mit Rückstau vorbeifahren, je Stunde; der Mittelwert über die auswertbaren Kalibrierprofile ist der Abfall der Zelle. **Auswertbar** heißt: mindestens 3 Zellen zu 0,2 km vor dem Engpass haben eine mittlere Geschwindigkeit unter 50 km/h (Rückstau ≥ 0,6 km), und die Zeitspanne vom ersten bis zum letzten solchen Zeitpunkt ist mindestens 5 Minuten lang. Die Spalte „Rückstau ≥ 0,6 km“ der Tabelle in Abschnitt 6 zählt dagegen die 20 Bewertungsprofile (andere Zufalls-Seeds) nur nach der Länge, ohne die Bedingung an die Zeitspanne; deshalb weichen die Zahlen von „auswertbar“ ab. **(CTM − Mikro) / Mikro** bezieht sich auf die Verzögerung je Profil (Fz·h, Zeit im System minus Fahrzeit bei freier Fahrt mit v₀), nur Bewertungsprofile mit Mikro-Verzögerung über 2 Fz·h. Parametersätze: der Vergleichssatz (T 1,5 s, a 1,4, b 2,0) ist ein eigener Satz, der Originalsatz (T 1,6 s, a 0,73, b 1,67, s₀ 2 m, l 5 m, v₀ 120 km/h) steht in Tabelle I bei Treiber, Hennecke und Helbing (2000); von dieser Quelle sind nur Teile über eine automatische Zusammenfassung gelesen (Stufe T, Abschnitt „Literatur und Lesestufen“), nicht der Aufsatz im Volltext.
* **Zufalls-Seeds** 21261211 bis 21261217 (Satz A, Satz B, Modelle, Rückstau, Mikro-Kalibrierung, Mikro-Bewertung, Greenshields), getrennt von allen anderen Demos; nichts wurde abgestimmt. Die Reihen werden von `tools/kfa_make_tables.py` erzeugt und eingefroren; `--check` rechnet eine Teilmenge nach.

## Befunde (gemessen, keine Behauptungen)

Alle Tabellen sind aus `data/kfa_*.json` erzeugt (`tools/kfa_readme_tables.py`); `tests/test_claims.py` baut jede Zeile neu und sucht sie hier. Einheiten: Fahrzeuge (Fz), Fahrzeugstunden (Fz·h), Prozent.

### 1. Das Handbeispiel und die Handrechnung gegen das CTM

Das Handbeispiel (Grundlast 3000 Fz/h, 30 Minuten lang 6500 Fz/h, Q_B = 5000 Fz/h) ist von Hand mit Brüchen gerechnet; die Handrechnung der App und das CTM geben dieselben Werte (`tests/test_handbeispiele.py`):

| Größe | ohne Abfall | Abfall 10 % |
|---|---|---|
| Abfluss bei Warteschlange (Fz/h) | 5 000 | 4 500 |
| Warteschlange am Ende der Spitze (Fz) | 750 | 1 000 |
| Rückstaufront (km/h) | -11,11 | -12,50 |
| Länge des Rückstaus nach 30 min (km) | 5,56 | 6,25 |
| Abbau danach (min) | 22,5 | 40,0 |
| Verzögerung (Fz·h) | 328,125 | 583,33 |
| Vielfaches gegen ohne Abfall | 1 | 1,778 |

Über die Profile des Generators weicht das CTM von der Handrechnung ab (Abweichung (CTM − Hand)/Hand, nur Paare mit Hand-Fläche ≥ 1 Fz·h):

| Profilsatz | Abfall δ | Paare (Hand ≥ 1 Fz·h) | Median (CTM − Hand) / Hand | 90 %-Quantil des Betrags | größter Betrag |
|---|---|---|---|---|---|
| A | 0 % | 163 | +0,001 % | 0,01 % | 0,1 % |
| A | 5 % | 176 | +0,198 % | 1,44 % | 7,5 % |
| A | 10 % | 178 | +0,383 % | 1,89 % | 10,3 % |
| A | 15 % | 178 | +0,484 % | 1,90 % | 7,9 % |
| B | 0 % | 174 | +0,001 % | 0,01 % | 0,0 % |
| B | 5 % | 184 | +0,190 % | 0,90 % | 5,3 % |
| B | 10 % | 188 | +0,379 % | 1,39 % | 16,2 % |
| B | 15 % | 188 | +0,469 % | 1,60 % | 7,4 % |

Das vorab gesetzte Kriterium A2 („alle Paare mit Hand ≥ 1 Fz·h unter 3 %“) ist verfehlt: 27 von 695 Paaren in Satz A und 20 von 734 in Satz B liegen darüber, im größten Fall 16,2 % (Satz A: 10,3 %, Satz B: 16,2 %). Auch die gelockerte Fassung „99 % der Paare unter 3 %“ ist verfehlt (3,9 % bzw. 2,7 % darüber). Mit der Schwelle Hand ≥ 10 Fz·h sind es 7 von 644 und 10 von 691 (1,1 % bzw. 1,4 %); auch das verfehlt die 99 %.

| Profilsatz | Schwelle für die Hand-Fläche | Paare | davon über 3 % | größter Betrag |
|---|---|---|---|---|
| A | ≥ 1 Fz·h | 695 | 27 | 10,3 % |
| A | ≥ 10 Fz·h | 644 | 7 | 5,1 % |
| B | ≥ 1 Fz·h | 734 | 20 | 16,2 % |
| B | ≥ 10 Fz·h | 691 | 10 | 5,9 % |

Alle 47 Paare über 3 % (beide Sätze, Hand ≥ 1 Fz·h) haben eine größte Hand-Warteschlange von höchstens 188 Fz, 45 von ihnen unter 100 Fz; in 46 von 47 liegt das CTM über der Handrechnung. Gegenzählung: Von den 110 Paaren mit Abfall und einer Warteschlange unter 100 Fz sind 45 über 3 %. Dass die Zellenlänge von 0,278 km die alleinige Ursache ist, ist damit nur gezählt, nicht getrennt gemessen; dass sie Mitursache ist, legt die Konvergenzreihe nahe (feinere Zellen: kleinerer Median und kleinerer größter Betrag), ohne den Anteil zu trennen.

Mit feineren Zellen sinkt die Abweichung; aus zwei Zellenlängen lässt sich die Ordnung nur grob abschätzen (im Median etwa 1):

| Zellen N | Zellenlänge (km) | Paare (60 Profile mal 3 Abfallwerte 5, 10, 15 %, Hand ≥ 1 Fz·h) | Median des Betrags | größter Betrag |
|---|---|---|---|---|
| 36 | 0,556 | 133 | 0,72 % | 17,0 % |
| 72 | 0,278 | 133 | 0,38 % | 10,3 % |

Bei halbierter Zellenlänge (N = 36 gegen 72) sinkt der Median des Betrags von 0,72 % auf 0,38 % (Faktor 1,92, gebildet aus den ungerundeten Medianen; zwei Zellenlängen, daher nur grob „Ordnung 1“), der größte Betrag von 17,0 % auf 10,3 %.

### 2. Um das Wievielfache steigt die Verzögerung?

Die Formel (ε + δ)/ε · (1 − l)/(1 − l − δ) für eine Rechteckspitze bei Grundlast l = 60 %, Zeilen ε, Spalten δ:

| ε | δ = 5 % | δ = 10 % | δ = 15 % |
|---|---|---|---|
| 5 % | 2,29 | 4,00 | 6,40 |
| 10 % | 1,71 | 2,67 | 4,00 |
| 20 % | 1,43 | 2,00 | 2,80 |
| 40 % | 1,29 | 1,67 | 2,20 |

Gemessen an den 240 Profilen je Satz (Median über die überlasteten Profile, Standardfehler in Klammern, Zahl der überlasteten Profile hinter dem Komma):

| Bereich der Überlast | Abfall δ | Satz A: Median (Standardfehler), Profile | Satz B: Median (Standardfehler), Profile |
|---|---|---|---|
| alle überlasteten Profile | 5 % | 1,60 (0,04), 163 | 1,64 (0,05), 174 |
| alle überlasteten Profile | 10 % | 2,43 (0,09), 163 | 2,60 (0,12), 174 |
| alle überlasteten Profile | 15 % | 3,69 (0,21), 163 | 3,69 (0,26), 174 |
| ε ≤ 0,10 | 5 % | 3,68 (0,29), 20 | 3,95 (0,49), 21 |
| ε ≤ 0,10 | 10 % | 8,33 (0,94), 20 | 9,83 (1,23), 21 |
| ε ≤ 0,10 | 15 % | 14,53 (1,90), 20 | 20,31 (2,99), 21 |
| 0,10 < ε ≤ 0,25 | 5 % | 2,16 (0,11), 43 | 2,07 (0,09), 55 |
| 0,10 < ε ≤ 0,25 | 10 % | 3,80 (0,28), 43 | 3,61 (0,23), 55 |
| 0,10 < ε ≤ 0,25 | 15 % | 6,05 (0,55), 43 | 5,68 (0,40), 55 |
| ε > 0,25 | 5 % | 1,47 (0,02), 100 | 1,50 (0,02), 98 |
| ε > 0,25 | 10 % | 2,12 (0,05), 100 | 2,19 (0,04), 98 |
| ε > 0,25 | 15 % | 3,02 (0,10), 100 | 3,08 (0,07), 98 |

Die Mediane der beiden Profilsätze liegen in den Bereichen alle, mittlere und große Überlast höchstens 0,37 auseinander; bei ε ≤ 0,10 mit nur 20 und 21 Profilen sind es bis 5,8 (Abfall 15 %: 14,5 gegen 20,3).

Median der Überlast ε je Bereich (überlastete Profile, Satz A / Satz B): ε ≤ 0,10: 0,076 / 0,076; 0,10 < ε ≤ 0,25: 0,163 / 0,178; ε > 0,25: 0,404 / 0,382; alle überlasteten Profile: 0,314 / 0,283. Zum Vergleich gibt die Formel (Grundlast 60 %, Abfall 5 %) beim Median von ε in den drei Bereichen 1,90, 1,49, 1,28, gemessen sind (Satz A) 3,68, 2,16, 1,47. Der Median von ε allein erklärt den Abstand zwischen der Formel-Tabelle und der Messung also nicht; die Spitzen der Profile sind Gauß-Kurven und keine Rechtecke, die Grundlast der Profile liegt zwischen 0,25 und 0,70 Q_B, und die Ursache des Abstands ist nicht getrennt gemessen.

Benannte Falle: „5 % Abfall machen die Verzögerung zum 1,60-fachen“ ist nur ein Median über alle überlasteten Profile (Satz A 1,60, Satz B 1,64). Bei einer Überlast ε ≤ 0,10 ist es das 3,7-fache (Satz A) bzw. 3,9-fache (Satz B), bei ε > 0,25 das 1,5- bzw. 1,5-fache. Ohne Überlast, Modell und Generator ist die Zahl nicht zu gebrauchen. Gegenfall: Liegt die Nachfrage unter Q_B, ist das Vielfache nicht definiert (Verzögerung 0).

### 3. Hängt das Vielfache am Abfallmodell?

Gleiche 150 Profile für alle Modelle. Das Vielfache wird über die 103 überlasteten Profile gebildet (Verzögerung ohne Abfall mindestens 1 Fz·h); die letzte Spalte zählt die Profile mit Hand-Fläche von mindestens 10 Fz·h (103, 109 und 115 je nach Abfall), deren CTM-Wert um mehr als 3 % von der Handrechnung abweicht:

| Abfallmodell | Abfall δ | Median des Vielfachen (Standardfehler) | Paarverhältnis zur Schwelle: Median, kleinstes | Profile mit Abweichung über 3 % von der Hand (von n mit Hand ≥ 10 Fz·h) |
|---|---|---|---|---|
| schwelle | 5 % | 1,68 (0,08) | 1,000, 1,00 | 1 von 103 |
| schwelle | 10 % | 2,65 (0,17) | 1,000, 1,00 | 1 von 109 |
| schwelle | 15 % | 3,93 (0,33) | 1,000, 1,00 | 5 von 115 |
| hysterese | 5 % | 1,68 (0,08) | 1,000, 1,00 | 1 von 103 |
| hysterese | 10 % | 2,65 (0,17) | 1,000, 1,00 | 1 von 109 |
| hysterese | 15 % | 3,93 (0,33) | 1,000, 1,00 | 5 von 115 |
| zwei | 5 % | 1,62 (0,07) | 0,964, 0,46 | 60 von 103 |
| zwei | 10 % | 2,56 (0,15) | 0,940, 0,41 | 82 von 109 |
| zwei | 15 % | 3,82 (0,28) | 0,928, 0,37 | 92 von 115 |
| zeitbegrenzt | 5 % | 1,29 (0,05) | 0,779, 0,46 | 102 von 103 |
| zeitbegrenzt | 10 % | 1,61 (0,10) | 0,637, 0,27 | 109 von 109 |
| zeitbegrenzt | 15 % | 1,95 (0,14) | 0,518, 0,12 | 115 von 115 |

Hysterese (nur im Test): in der Messreihe auf 0,1 % dieselbe Verzögerung wie die Schwelle in 103, 102 und 103 von 103 Profilen (Abfall 5, 10, 15 %).

Bei Abfall 10 % und 103 überlasteten Profilen: Schwelle Median das 2,65-fache; Zwei Kapazitäten das 2,56-fache (im Paar mit der Schwelle im Median 0,940, kleinstes Verhältnis 0,41); die Annahme „höchstens 15 min“ senkt den Median auf das 1,61-fache (Paarverhältnis 0,637, kleinstes 0,27).

Zwei Kapazitäten hat im Paar mit der Schwelle eine kleinere Verzögerung, weil der Abfall dort nur bei gestauter Vorzelle gilt (Modellannahme): im Median 0,964, 0,940 und 0,928 (Abfall 5, 10, 15 %), kleinstes Verhältnis 0,37 bis 0,46; von der Handformel weicht es in 60 von 103, 82 von 109 und 92 von 115 Profilen um mehr als 3 % ab.

### 4. Wann gilt die Formel nicht? Der Messhorizont

Rechteckspitze mit ε = 0,40 auf Grundlast 0,6 Q_B, Abfall 10 %, Modell Schwelle. Die letzte Spalte gibt die längste zusammenhängende Kette gestauter Zellen (Dichte je Spur über ρ_c) unmittelbar vor der Engpasszelle im Lauf „Grundlast bis zum Abbau“ an; die vertikale Warteschlange am Zugang gehört nicht dazu:

| Dauer der Spitze (min) | Formel | CTM, Nachfrage endet 1 h nach der Spitze | CTM, Grundlast bis zum Abbau | Längster Rückstau im CTM (Zellen vor dem Engpass, höchstens 66) |
|---|---|---|---|---|
| 15 | 1,667-fach | 1,667-fach | 1,667-fach | 14 (3,9 km) |
| 30 | 1,667-fach | 1,667-fach | 1,667-fach | 27 (7,5 km) |
| 60 | 1,667-fach | 1,556-fach | 1,667-fach | 52 (14,4 km) |
| 120 | 1,667-fach | 1,434-fach | 1,667-fach | 66 (18,3 km) |

Bei einer Spitze von 120 Minuten liegt das gemessene Vielfache mit Nachfrage bis eine Stunde nach der Spitze bei 1,434, mit Grundlast bis zum Abbau bei 1,667 (Formel 1,667); dieselbe Strecke von 20 km, also hängt die Abweichung am Messhorizont und nicht an der Streckenlänge. Der längste Rückstau im CTM reicht bei einer Spitze von 60 Minuten über 52 der 66 Zellen vor dem Engpass, bei 120 Minuten über alle 66 (18,3 km), und am Zugang wächst die Warteschlange dann bis 1 700 Fz; auch dann trifft das CTM die Formel, solange die Grundlast bis zum Abbau anhält; die Zugangswarteschlange ist in der Verzögerung enthalten.

Beispiel kleiner Warteschlangen: zuerst 30 Minuten Grundlast mit 3000 Fz/h, dann eine Spitze von nur 30 Sekunden mit 5100 Fz/h, danach 2 Stunden mit 4700 Fz/h; nach diesen 2 Stunden endet die Nachfrage (Zufluss 0, die Rechnung läuft bis die Strecke leer ist). Abfall 10 %. Die Warteschlange von 5 Fz wächst, weil der Abfluss unter dem Zufluss bleibt, solange sie besteht; zwei Kapazitäten löst sie sofort auf, weil der Abfall dort erst bei gestauter Vorzelle greift:

| Verfahren | Verzögerung (Fz·h) |
|---|---|
| Handrechnung | 428,2 |
| CTM, Schwelle | 428,3 |
| CTM, zwei Kapazitäten | 0,0 |
| CTM, zeitbegrenzt | 0,0 |

### 5. Rückstau auf die Zufahrt (Konstruktion mit Rechenprobe)

120 Profile je Stauraum, β = 20 %, Abfall 10 %, Modell Schwelle:

| Stauraum D (Zellen) | Länge (km) | Profile mit Rückstau über die Abfahrt (von 120) | mittlere Dauer dort (min) | Verzögerung der Abfahrer (Fz·h) | Verzögerung der Engpass-Nutzer (Fz·h) | Abfahrer / Engpass-Nutzer | Vorhersage Hand: beide ja / nur Vorhersage / nur CTM / beide nein |
|---|---|---|---|---|---|---|---|
| 40 | 11,11 | 0 | 0,0 | 0 | 8148 | 0,000 | 0 / 0 / 0 / 120 |
| 20 | 5,56 | 1 | 40,8 | 28 | 8148 | 0,003 | 1 / 0 / 0 / 119 |
| 10 | 2,78 | 5 | 40,4 | 203 | 8148 | 0,025 | 5 / 7 / 0 / 108 |
| 5 | 1,39 | 24 | 32,4 | 656 | 8148 | 0,080 | 24 / 4 / 0 / 92 |
| 2 | 0,56 | 32 | 42,7 | 1326 | 8148 | 0,163 | 32 / 4 / 0 / 84 |

Die Verzögerung der Engpass-Nutzer ist für alle fünf Stauräume dieselbe (8 148 Fz·h), auch dort, wo der Rückstau die Abfahrt nie erreicht: das folgt aus der Bauweise des Abzweigs und ist kein Test einer Hypothese. Gemessen sind nur die Zählungen der Tabelle; die Abfahrer verlieren 656 Fz·h bei 5 Zellen und 1 326 Fz·h bei 2 Zellen.

Die Vorhersage „Rückstaulänge der Handrechnung größer als der Stauraum“ übertreibt und übersieht keinen Fall: nur CTM = 0 in allen fünf Stauräumen zusammen, nur Vorhersage = 15.

Rechenfehler-Beispiel: Die Handformel mit der Gesamtnachfrage statt der der Engpass-Nutzer gibt 79 376 Fz·h gegen 8 148 bis 9 474 Fz·h Gesamtverzögerung im CTM (Engpass-Nutzer plus Abfahrer, je nach Stauraum; das 8,4- bis 9,7-fache, Summen über alle 120 Profile); das zeigt nur, dass eine falsche Formel falsch ist.

Ob Abfahrer in einer wirklichen Anlage einen Teil der Verzögerung der Engpass-Nutzer verursachen oder die Abfahrt blockieren, sagt dieses Modell nicht: Die Abfahrt hat hier keine eigene Kapazitätsgrenze.

### 6. Mikro gegen Makro (Absatz mit eingefrorenen Zahlen)

| Parametersatz | Engpassart | Variante | δ | Rückstau ≥ 0,6 km (von 20 Bewertungsprofilen) | (CTM − Mikro) / Mikro, Median | 10 %- bis 90 %-Quantil | Betrag max | Rangkorrelation |
|---|---|---|---|---|---|---|---|---|
| Vergleichssatz (T 1,5 s, a 1,4, b 2,0) | Engpass durch Zeitlücke | CTM ohne Abfall | 0,000 | 14 | -1,8 % | -5,0 % bis -0,5 % | 9,6 % | 0,997 |
| Vergleichssatz (T 1,5 s, a 1,4, b 2,0) | Engpass durch Zeitlücke | CTM mit Abfall aus dem Abfluss | 0,025 | 14 | +3,2 % | +2,7 % bis +3,9 % | 5,9 % | 0,998 |
| Vergleichssatz (T 1,5 s, a 1,4, b 2,0) | Engpass durch Zeitlücke | CTM mit auf die Verzögerung kalibriertem Abfall | 0,020 | 14 | +1,6 % | +0,6 % bis +2,2 % | 3,7 % | 1,000 |
| Vergleichssatz (T 1,5 s, a 1,4, b 2,0) | Engpass durch Wunschgeschwindigkeit | CTM ohne Abfall | 0,000 | 2 | -4,3 % | -5,2 % bis -3,1 % | 5,5 % | 0,998 |
| Vergleichssatz (T 1,5 s, a 1,4, b 2,0) | Engpass durch Wunschgeschwindigkeit | CTM mit auf die Verzögerung kalibriertem Abfall | 0,080 | 2 | +3,2 % | -3,1 % bis +14,6 % | 18,8 % | 0,988 |
| Tabelle I des Originalaufsatzes (T 1,6 s, a 0,73, b 1,67) | Engpass durch Zeitlücke | CTM ohne Abfall | 0,000 | 15 | -16,4 % | -37,3 % bis -2,8 % | 41,0 % | 0,982 |
| Tabelle I des Originalaufsatzes (T 1,6 s, a 0,73, b 1,67) | Engpass durch Zeitlücke | CTM mit Abfall aus dem Abfluss | 0,124 | 15 | +31,8 % | +24,6 % bis +34,6 % | 37,9 % | 0,998 |
| Tabelle I des Originalaufsatzes (T 1,6 s, a 0,73, b 1,67) | Engpass durch Zeitlücke | CTM mit auf die Verzögerung kalibriertem Abfall | 0,060 | 15 | -0,7 % | -16,7 % bis +6,1 % | 20,1 % | 0,997 |
| Tabelle I des Originalaufsatzes (T 1,6 s, a 0,73, b 1,67) | Engpass durch Wunschgeschwindigkeit | CTM ohne Abfall | 0,000 | 0 | -6,8 % | -8,3 % bis -4,4 % | 8,4 % | 0,988 |
| Tabelle I des Originalaufsatzes (T 1,6 s, a 0,73, b 1,67) | Engpass durch Wunschgeschwindigkeit | CTM mit auf die Verzögerung kalibriertem Abfall | 0,080 | 0 | -0,2 % | -4,0 % bis +4,2 % | 8,5 % | 0,989 |

Aus dem Abfluss des Mikromodells gemessen liegt der Abfall im Mittel bei 2,5 % (Vergleichssatz, 13 von 20 Kalibrierprofilen auswertbar: Rückstau von mindestens 0,6 km über eine Zeitspanne von mindestens 5 Minuten) und 12,4 % (Tabelle I des Originalaufsatzes, 11 von 20). Das CTM mit dem Wert aus dem Abfluss liegt beim Original-Satz +31,8 % über dem Mikromodell (ohne Abfall -16,4 %); mit dem auf die Verzögerung kalibrierten δ = 0,06 im Median -0,7 % (Betrag bis 20,1 %).

Der aus dem Abfluss gemessene Abfall des Originalsatzes ist das 4,9-fache des Vergleichssatzes (aus den ungerundeten Mittelwerten; Kriterium vorab: mindestens das Doppelte, erfüllt); das auf die Verzögerung kalibrierte δ = 0,06 ist etwa halb so groß wie der Abflusswert 12,4 %. In den Zellen mit Wunschgeschwindigkeits-Engpass bildet sich fast kein Rückstau (je Zelle die Spalte „Rückstau ≥ 0,6 km“): dort ist der Abfall nicht messbar, die Zeilen prüfen nur die Verlangsamung. Die Rangkorrelation liegt in allen Zeilen nahe 1 und trennt die Varianten kaum; entscheidend ist die Größe.

### 7. Voraussetzung Dreieck

60 Profile, Greenshields-Diagramm (v_f 100, ρ_j 150, ρ_c 75, Kapazität je Spur 3750 Fz/h, Q_B = 7500 Fz/h):

| Abfall δ | Profile (Hand ≥ 10 Fz·h) | roh: Median (CTM − Hand) / Hand | nach Abzug der Verlangsamung: Median | nach Abzug: größter Betrag |
|---|---|---|---|---|
| 0 % | 40 | +251 % | -11,8 % | 30 % |
| 10 % | 42 | +97 % | -10,7 % | 31 % |

Mit Greenshields statt des Dreiecks ist die rohe Abweichung +251 % (Abfall 0) bzw. +97 % (Abfall 10 %), weil freie Fahrt bei hoher Dichte langsamer als v_f ist; nach Abzug der Verlangsamung ohne Engpass bleiben im Median -11,8 % und -10,7 %, im größten Betrag 30 % und 31 %. Die Handformel nimmt v_f als freie Geschwindigkeit an; das Dreieck erfüllt das, Greenshields nicht. „Nach Abzug der Verlangsamung“ heißt: von der Verzögerung im CTM wird die Verzögerung desselben Profils im CTM ohne Engpass (3 Spuren auch an der Engpasszelle, Abfall 0) abgezogen, bevor die Abweichung zur Hand gebildet wird. Die Zahl der Profile mit Hand-Fläche von mindestens 10 Fz·h ist beim Abfall von 10 % größer als bei 0 %, weil die Hand-Fläche mit Abfall wächst.

## Ehrliche Grenzen

* **Der Abfall ist eine Annahme:** 0 bis 15 % mit scharfer Schwelle. Die Wahl des Modells ändert den Median des Vielfachen bei „zwei Kapazitäten“ gegenüber der Schwelle wenig (Paarverhältnis im Median nahe 1), im einzelnen Profil aber bis weit darunter; die vorgegebene Annahme „höchstens 15 Minuten“ senkt den Median deutlich (Abschnitt 3). Die Demo misst keinen Abfall an echten Straßen.
* **Ein Vielfaches ist eine Funktion von Überlast, Modell und Generator.** Ohne diese Angaben ist keine einzelne Zahl zu gebrauchen; die Mediane zweier Sätze liegen bei kleiner Überlast (nur wenige Profile) weit auseinander, sonst dicht beieinander (Abschnitt 2).
* **Die Handformel gilt für eine Punktwarteschlange** und eine Rechteckspitze mit Grundlast bis zum Abbau. Bei Zellen von 0,278 km weicht das CTM bei kleinen Warteschlangen ab (Abschnitt 1), und das Kriterium A2 ist verfehlt; die Ursache der Ausreißer ist gezählt, nicht getrennt gemessen (die Konvergenzreihe legt die Zellenlänge als Mitursache nahe).
* **Dreieck-Diagramm:** mit Greenshields gilt die Handformel nicht (Abschnitt 7); andere Diagramme sind nicht gemessen.
* **Abfahrt ohne eigene Kapazitätsgrenze:** der Rückstau-Reiter ist eine Konstruktion; eine Abfahrt mit Kapazitätsgrenze ist nicht gemessen. Die Frage, ob die Zugangswarteschlange (in der Verzögerung enthalten) die Strecke allein vom Zugang trennt, ist auf einer kurzen Strecke nicht neu gemessen.
* **Mikro gegen Makro nur an zwei Zellen mit Rückstau:** der Abfall des Mikromodells hängt am Parametersatz; die Parameter des Originalsatzes sind nur aus Teilen über eine automatische Zusammenfassung gelesen (Stufe T), nicht im Volltext, und vor einer Veröffentlichung am Original zu prüfen. IDM-Parameter und Stabilität führt stringstabilitaet-demo.
* **Das Modell „zwei Kapazitäten“** bildet die Idee von Srivastava und Geroliminis (2013) nach, nicht ihr Verfahren (nur die Kurzfassung gelesen, Stufe K); „zeitbegrenzt“ und der Name „Hysterese“ sind Eigenwahl. Die Literaturangaben zur Spanne des Abfalls stammen aus Han u. a. (nur Teile über eine automatische Zusammenfassung, Stufe T); Cassidy und Bertini 1999 und Chung u. a. 2007 sind nur dort zitiert (Stufe S) und nicht am Original geprüft (Fundstellen: Abschnitt „Literatur und Lesestufen“).
* **Eine Dichte je Spur, kein Spurwechsel, kein Fahrerverhalten:** Spurwahl und Spurwechsel am Engpass sind nicht modelliert; was ein Abfall für eine Zuflussregelung bedeutet, untersucht auffahrt-dosierung-demo.
* **Der Browser wurde für diese Demo nicht benutzt:** Die Tests laufen mit Streamlits AppTest; Darstellung und Bedienung im Browser sind nicht geprüft.

## Befunde und Korrekturen gegenüber dem Plan

Der Plan beruhte auf Messungen eines Vorläufers mit anderen Zufalls-Seeds; die Reihen sind mit dem Erzeuger dieser Demo neu gemessen. Wo sich etwas verschob, steht es hier, ohne die Zahlen des Plans zu wiederholen.

* **Kriterium A2 ist auch bei Hand ≥ 10 Fz·h verfehlt.** Der Plan nannte die Schwelle Hand ≥ 10 Fz·h als bestanden; mit den Zufalls-Seeds dieser Demo liegen 7 von 644 und 10 von 691 Paare darüber (Abschnitt 1). Die Aussage lautet deshalb: „größte Abweichung 16,2 %, in einer kleinen Minderheit der Paare über 3 %“, nicht „99 % unter 3 %“.
* **Ausreißer:** der Plan führte einen einzelnen Fall mit offener Ursache; er erscheint mit den neuen Zufalls-Seeds nicht mehr. Gemessen ist nur, dass die Paare über 3 % durchweg kleine Warteschlangen haben (Abschnitt 1); die Deutung „Zellenlänge“ ist nicht getrennt gemessen (die Konvergenzreihe in Abschnitt 1 legt sie als Mitursache nahe).
* **Rohe Abweichung bei Greenshields:** bei Abfall 10 % liegt sie hier deutlich unter dem Bereich, den der Plan für beide Abfälle nannte (Abschnitt 7); die Aussage „nach Abzug der Verlangsamung im Median etwa −11 %“ bleibt.
* **Rückstau über die Abfahrt:** die Zahl der Profile mit Rückstau über die Abfahrt ist mit den neuen Profilen kleiner als im Plan (bei 2 Zellen 32 von 120, bei 20 Zellen 1); „übertreibt, übersieht nie“ gilt weiter (Abschnitt 5).
* **Mikro:** die Größenordnung des Plans bleibt (Abfluss-Abfall des Originalsatzes rund das Fünffache des Vergleichssatzes, Überschätzung des CTM mit dem Abflusswert, Beseitigung durch Kalibrierung auf die Verzögerung); die Einzelwerte sind neu gemessen (Abschnitt 6).
* **Die Erklärung „Rückstau füllt die 20-km-Strecke“** erklärt die Abweichung bei langen Spitzen nicht: Der Rückstau füllt bei der Spitze von 120 Minuten alle Zellen vor dem Engpass (bei 60 Minuten nicht, Tabelle in Abschnitt 4), aber die Formel trifft auch dann, wenn die Grundlast bis zum Abbau anhält; die Abweichung hängt am Messhorizont (Abschnitt 4).
* **Aussagen des Plans, die hier nicht stehen:** „Gedächtnis des Abfalls erklärt die Ausreißer“ (Hysterese beseitigt sie nicht, Abschnitt 3), „CTM = Handformel auf 0,06 %“ (nur bei δ = 0, Abschnitt 1) und jede Aussage über echte Straßen.

## Literatur und Lesestufen

Lesestufen: **T** = nur Teile der Quelle über eine automatische Zusammenfassung der Seite gelesen, nicht im Volltext; **K** = nur Kurzfassung (Abstract) gelesen; **S** = nur aus einer anderen Arbeit oder aus einer Suchzusammenfassung bekannt. Keine Quelle ist im Volltext gelesen; alle Angaben sind vor einer Veröffentlichung am Original zu prüfen.

| Quelle | Verwendet für | Stufe |
|---|---|---|
| Han, Liu, Liu, Leclercq, arXiv 2602.22019, Einleitung | Spanne des Abfalls je Stelle (etwa 3 bis 18 %); dort zitiert: Cassidy und Bertini 1999, Chung u. a. 2007, Srivastava und Geroliminis 2013 | T |
| Cassidy und Bertini 1999 (bei Han u. a. zitiert) | Spanne des Abfalls | S |
| Chung u. a. 2007 (bei Han u. a. zitiert) | der Abfall schwankt an einer Stelle im Zeitverlauf | S |
| Srivastava und Geroliminis (2013), Transportation Research Part C 30, 161–177 | Idee des Modells „zwei Kapazitäten“ | K |
| Treiber, Hennecke und Helbing (2000), Physical Review E 62, 1805 | IDM-Parameter des Originalsatzes (Tabelle I) | T |

## Tests

`python -m pytest tests -q` (Test-venv, `requirements-dev.txt`): **302 Tests**, davon werden bis zu 3 übersprungen, wenn die Nachbar-Demos mit Kopien des CTM-Kerns und die RNG-Vorlage nicht im Ordner liegen (im letzten Lauf lagen alle da, keiner übersprungen). Laufzeit rund 4,5 Minuten.

* **Handbeispiele** (`test_handbeispiele.py`): die Brüche aus dem Plan (Warteschlange 750 und 1000 Fz, Fläche 328,125 und 1750/3 Fz·h, Vielfaches 16/9, Rückstaufront), die Vielfaches-Formel in 48 Fällen gegen Brüche und Handschleife, CTM gegen Hand, Abfallmodelle (390,0 / 953,3 / 946,1 / 539,7 Fz·h), Messhorizont, kleine Warteschlangen, Abzweig, Greenshields, IDM-Kapazität per Gittersuche.
* **Orakel** (`test_oracle_kapazitaetsabfall.py`): Verzögerung aus Zählkurven in 1-s-Schritten, Vielfaches gegen die Formel, Rückstaufront aus Fahrzeugerhaltung und aus den Dichten des CTM, das CTM gegen eine zweite Umsetzung mit Schleifen (alle Abfallmodelle, Abzweig), Spearman gegen scipy.
* **Eigenschaften** (`test_eigenschaften.py`): Profilgenerator, Abfallmodelle an Mini-Instanzen von Hand, Nachfrage unter Q_B gibt 0, Verzögerung wächst mit δ, Nullspaltenregel (jedes Modell schaltet), Bilanz und Dichtegrenzen, Abzweig, gleiche Dichten wie der CTM-Kern aus Stück 1.
* **Kopien** (`test_kopien.py`): CTM-Kern und Zufallszahlen sind byte-gleich mit ihren Vorlagen und Nachbarn (Hash immer, Vergleich nur wenn der Nachbarordner da ist); **modul_frisch**, **Verdikte, Presets, Layout** an von Hand gesetzten Werten, jedes Preset in jeder Reglerstellung.
* **Messreihen** (`test_tabellen.py`): jede Datei in `data/` ist vollständig und endlich; `tools/kfa_make_tables.py --check` rechnet eine Teilmenge neu, und eine veränderte Datei wird gefunden.
* **Aussagen** (`test_claims.py`): jede Tabelle und jeder Satz mit Zahlen dieser README wird aus `data/` neu gebildet und gesucht; die Zahlen der Kernantworten und Verdikte der App ebenso.
* **Oberfläche:** AppTest-Rauchtest (jeder Button, jeder Regler am Minimum und Maximum), jedes Preset, alle Experimente einzeln, Footer, Laufzeit-Importe.

Nicht geprüft: der Browser (Darstellung, Mausbedienung), ein Lauf unter Linux und der Streamlit-Server (`streamlit run`).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (Port 11312, keine Nutzungsstatistik) |
| `app.py` | Streamlit-App: Ergebnis, drei Kernfragen, drei Experimente, Absatz Mikro, Grenzen, 📐-Expander |
| `kfa_constants.py` | Regler-Grenzen, feste Annahmen, Farben, Presets |
| `kfa_ctm.py` | **CTM-Kern** (Godunov, Senden/Empfangen, Zeitschritt, Lauf); Kopie aus Stück 1, geändert nur zusammen mit den Kopien |
| `kfa_engpass.py` | Profilgenerator, CTM mit Engpass und Abzweig, Abfallmodelle, Handrechnung am Warteschlangendiagramm, Formeln |
| `kfa_evaluation.py` | Analysen, Verdikte als reine Funktionen, Kernantworten |
| `kfa_layout.py` | Fester Kopf (Stylesheet) |
| `kfa_messreihen.py` | Auswertung der eingefrorenen Reihen (Mediane, Standardfehler, Zählungen) |
| `kfa_mikro.py` | IDM, Gleichgewichts-Diagramm, CTM mit tabelliertem Diagramm, Rangkorrelation |
| `kfa_presets.py` | Permalink (Begrenzen), Presets (Schnellstart in der Seitenleiste, aktives Preset hervorgehoben) |
| `kfa_rng.py` | Zufallszahlen (SplitMix64, byte-gleiche Kopie der Vorlage) |
| `kfa_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update der Cloud neu (Kopie aus Stück 1) |
| `data/kfa_*.json` | eingefrorene Messreihen (Handformel, Modelle, Rückstau, Mikro) |
| `requirements-dev.txt` | Laufzeit plus pytest und scipy (nur Orakel-Test) |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt): streamlit, numpy, plotly |
| `tools/kfa_make_tables.py` | erzeugt `data/` neu und prüft eine Teilmenge (`--check`) |
| `tools/kfa_readme_tables.py` | erzeugt die Tabellen und Sätze dieser README aus `data/` |
| `tests/` | Handbeispiele, Orakel, Eigenschaften, Kopien, Verdikte, Presets, Layout, AppTest, Claims, Tabellen, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* **Kein Mikro-Reiter mit Live-Läufen:** der Absatz „Mikro gegen Makro“ zeigt nur eingefrorene Zahlen; der Eigen-Abfall im Mikromodell gehört zu stringstabilitaet-demo.
* **Keine Zuflussregelung:** was der Abfall für die Wirksamkeit einer Dosierung bedeutet, steht in auffahrt-dosierung-demo.
* **Kein Trapez-Diagramm, kein Spurwechsel am Engpass.**
* **Keine Abfahrt mit eigener Kapazitätsgrenze** und kein Rückstau, der sich auf der Zufahrt ausbreitet und dort selbst blockiert.
* **Kein PDF-Export** der Ergebnisse.
* **Keine Messdaten:** nichts ist gegen reale Zähldaten geprüft; der Abfall bleibt eine Annahme.

## Lokal ausführen

```bash
pip install -r requirements-dev.txt
streamlit run app.py
pytest tests/ -v
```

Die eingefrorenen Reihen neu erzeugen: `python tools/kfa_make_tables.py --teil alle` (längere Laufzeit, der Teil „mikro“ ist der größte); `python tools/kfa_make_tables.py --check` rechnet eine Teilmenge nach und vergleicht.

Gebaut mit Streamlit, Plotly und NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
