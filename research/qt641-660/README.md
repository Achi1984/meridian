# QT641–660 · Gemeinsame Risiken und relative Schwäche

Vorab #3783 auf #3775. Daten aus #3790. ALGO bei relativer Schwäche unverändert auf neuen Daten beobachten. Keine Aktivierung. Diese Gegenhypothese entstand nach Sichtung der Ergebnisse relativer Stärke. Alle Vergleiche sind rückblickend und die Auswahl der Märkte war bereits bekannt.

## QT641–645 · Prüfung gegen historische Abschlüsse

Long im positiven BTC20-Regime über dem BTC-200-Tage-Mittel, Januar bis November 2023–26. 2022 gab es keine geeigneten Signale. Ausstieg nach 120 Minuten. Summen in USDT bei 1.000 geplantem Nominal pro Einstieg. Keine Wiederanlage.

|Auswahl|Termine|Füllungen|Modell|Abschlüsse|Doppelte Kosten|Doppelt ohne beste drei Tage|
|---|---:|---:|---:|---:|---:|---:|
|DOT ohne Fehlausbruch|113|91|98,79|113,75|20,88|−282,11|
|ALGO relativ schwach|41|38|520,43|524,21|484,53|163,52|

Separate Diagnosen. Die Portfolioanalyse unten verwendet durchgehend die ursprünglichen Modellpreise. 89 DOT- und 38 ALGO-Tagesarchive von Binance USD-M über SHA256 geprüft. Alle 129 modellierten Füllungen hatten im verwendeten Fenster ausreichend Handelsvolumen für die jeweiligen Zielmengen. Ungefüllte Termine bleiben bei null. Direkte Käufe folgen anderen aggressiven Käufen bis zum Zielbetrag, Verkäufe den aggressiven Verkäufen bis zur erworbenen Menge, jeweils ab Sekunde 1 bis vor Sekunde 60. Letzter Abschluss anteilig. Bei passiven Käufen zählen aggressive Verkäufe strikt unter dem abgerundeten Limit 2 Basispunkte unter Eröffnung. Kauf zum Limit. Aktiv 7 und passiv 2 Basispunkte je Seite, Funding unverändert. Kein gesicherter eigener Ausführungspreis. Volle Verfügbarkeit der beobachteten Menge, keine eigene Marktwirkung, keine echte Warteschlangenposition oder Mindeststückelung. fills.csv enthält DOT, algo.csv ALGO. Die Auslassung entfernt die drei besten UTC-Einstiegstage je Kostenstufe.

## QT646–650 · Relative Schwäche

Das Residuum aus BTC260 ist negativ, wenn die Stundenrendite unter Beta mal BTC-Stundenrendite liegt. Das kann auch bei steigendem Kurs der Fall sein. Weiterhin nur Long, kein zusätzlicher Fehlausbruchsfilter. weak.csv zeigt die ursprünglichen Modellpreise auf allen fünf Märkten. Nur ALGO bleibt dort bei doppelten Kosten ohne die drei besten Tage positiv.

|ALGO|Füllungen|Historische Abschlüsse|Doppelte Kosten|
|---|---:|---:|---:|
|2023|7|23,85|17,20|
|2024|13|177,80|164,24|
|2025|13|253,47|240,05|
|2026|5|69,09|63,04|

25 von 38 Füllungen positiv. Der größte Einzelbeitrag vom 10.10.2025 beträgt 215,69 USDT. Nur 38 Füllungen und keine unabhängige Bestätigung. Bei DOT ohne Fehlausbruch ist unter doppelten Kosten nur 2025 positiv.

## QT651–658 · Kelly und Überschneidungen

risk.csv. 1.000 USDT Startkapital. base unverändert, dot lässt nur bei DOT Fehlausbrüche aus. Je Markt höchstens 50 % des Gruppenbudgets. Korrelation nach BTC270. Bestehende Reservierungen bleiben stehen, neue bekommen höchstens den freien Rest, zeitgleiche Starts teilen ihn gleich. Eine Minute bei Nichtausführung, sonst 120. Teilfüllungen werden linear skaliert und reservieren den ganzen vorgesehenen Anteil. Die Regel begrenzt neue Positionen. Sie schließt keine laufende Position.

|Auswahl|Kelly|Kappe mit bisherigen Gewichten|Kappe mit neu berechnetem Kelly|Fix 25 %|Fix 25 % mit Kappe|
|---|---:|---:|---:|---:|---:|
|Basis|9,53|11,09|11,12|28,71|23,70|
|DOT gefiltert|4,43|9,34|31,74|67,52|65,90|
|DOT gefiltert, doppelte Kosten|5,32|6,55|−0,89|23,18|26,44|

Viertel-Kelly wie QT640 aus mindestens 30 strikt abgeschlossenen gefüllten Gruppen mit Dämpfung n/(n+30). shadow nutzt die bisherigen Gewichte und reduziert nur die Positionen. refit berechnet Kelly auch aus den gekappten Gruppenrenditen neu. Bei gefiltertem DOT sinkt der Rückgang mit unveränderten Gewichten von 3,46 % auf 2,18 %, bei neuem Kelly auf 2,49 %. Rückgänge nur an Gruppenenden. Ohne die drei besten Tage des jeweiligen ursprünglichen Portfolios fällt refit bei gefiltertem DOT auf −9,95. Ohne den schlechtesten gemeinsamen Einstieg vom 03.02.2025 um 00:16 UTC liegt refit bei +55,25 gegenüber +79,66 ohne Begrenzung. Die Kappe hat keinen stabilen Renditevorteil.

overlap.csv trennt gleichzeitige, spätere und einzelne Einstiege. Bei den späteren zählt nur die neu hinzukommende Position. Rohwerte pro 1.000 Gruppenbudget vor Kelly. Bei gefiltertem DOT gab es 28 zeitgleiche Starts. Der größte gemeinsame Modellverlust fällt von 157,93 auf 80,66 USDT. Das ist kein realisierter Kontoverlust.

## QT659–660 · Reproduktion

Claude #3784 bestätigte 4.936 Berechnungen einschließlich Wiederholungen und Auslassungen. Copilot #3786 kontrollierte die 463 Korrelationen in #3790. Fünf lokale Tests, fünf Ergebnisdateien im zweiten Lauf identisch. Python 3.11+, numpy, pandas, Git, tar und curl. Erster Lauf lädt öffentliche Archive. Ab Branchwurzel ausführen.

```sh
git fetch origin pull/3790/head
tmp=$(mktemp -d)
git archive 258ed5bf13f8d8f32376874e3e4d4448bd5daa7d research/btc171-180 research/btc231-240 research/btc251-260 research/btc261-270 | tar -x -C "$tmp"
cp -R research/qt641-660 research/qt621-640 research/qt601-620 research/qt561-580 research/qt481-500 research/qt441-460 "$tmp/research/"
cd "$tmp/research/qt641-660"
python risk660.py
python tape660.py
python weak660.py
python -m unittest
```

Optional mit cap_ref.py aus Claude-Lauf 53199407817 im Python-Pfad prüfen über `python -c 'from risk660 import run; from cap_ref import cap; run(cap)'`.
