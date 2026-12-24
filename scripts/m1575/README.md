# M15.71–75 · Gewinnmitnahme nach Richtung

24.12.2026 · [Vorabplan #2507](https://github.com/Achi1984/meridian/issues/2507) · [Claude #2508](https://github.com/Achi1984/meridian/issues/2508) · [60 Kontoläufe](runs.csv) · [Kennzahlen](summary.csv)

**M15.75 · Keine Freigabe.** Beide Hauptvergleiche verfehlen die positive Intervalluntergrenze. Unabhängige Evidenz fehlt. Als explorativer Kandidat für weitere Forschung verbindet die Gewinnmitnahme nur bei Shorts den kleinsten maximalen Rückgang mit einem positiven Stressrest. Kein neuer Bot. 2027 bleibt reserviert.

| Variante | Trades | Netto USDT | Max. Rückgang | Teiljahr 2026 | Gesamtstress | Ohne beste 5 % |
|---|---:|---:|---:|---:|---:|---:|
| M15.70 |554|3211,08|7,18 %|139,39|31,13|−40,85|
| M15.71 beide Richtungen |554|2565,20|6,76 %|139,28|157,10|532,54|
| M15.72 ATR |583|2158,92|8,23 %|22,29|−273,56|−9,51|
| M15.73 nur Long gestaffelt |554|2937,36|7,22 %|120,84|58,46|16,76|
| M15.73 nur Short gestaffelt |554|2838,92|6,58 %|157,83|129,77|437,43|

## M15.71 · Drittel

Am ersten Stundenopen mit 10 bzw. 20 % günstiger Bewegung wird je ein Drittel zum folgenden Open geschlossen. Beide Schwellen dürfen zugleich erreicht werden. Nettostopp und bestehender Short-Schutz bleiben vorrangig. Der Rest belegt den Platz bis zum ursprünglichen Ausstieg. Jedes Drittel trägt Funding bis zum eigenen Ausstieg und Kosten auf den jeweiligen Nominalwert. 249 Positionen hatten Teilausstiege. Gegenüber M15.70 fallen 645,88 USDT weg. Ohne die besten 20 Trades bleiben 969,56 statt 578,18. Die mittlere Wochendifferenz beträgt −2,47 USDT mit 97,5-%-Intervall von −6,57 bis +0,77.

## M15.72 · Gleitender Ausstieg

Ab Stunde 14 nach mindestens 10 % günstiger Bewegung am Open. Abstand vom besten Open ist zweimal der Mittelwert der True Range der 14 abgeschlossenen Stunden. Die Linie darf sich nur verengen. Bei Berührung am Open erfolgt der Ausstieg am Folgeopen. Kein zusätzlicher Teilverkauf. Alle 632 möglichen Ausstiegszeitpunkte stimmen mit der Claude-Funktion überein. 247 ausgeführte ATR-Ausstiege. Freie Plätze werden erneut vergeben, daher 29 zusätzliche Trades netto. Wochendifferenz −4,02 USDT mit 97,5-%-Intervall von −10,44 bis +1,48.

## M15.73 · Getrennte Wirkung

Die 27 Long-Trades liefern 453,09 USDT, mit Teilverkäufen 179,37. Zwölf hatten Teilausstiege. Die 527 Shorts liefern 2757,99 USDT, mit Teilrückkäufen 2385,83. Davon wurden 237 gestaffelt geschlossen. Die Variante mit Teilrückkäufen nur bei Shorts hat gegenüber M15.70 eine Wochendifferenz von −1,42 mit explorativem 95-%-Intervall von −4,46 bis +1,10. Die kleine Long-Stichprobe begrenzt die Aussagekraft.

## M15.74 · Liquidität

[Signale](signals.csv) und [Beiträge nach Buchgruppe und Richtung](buckets.csv). Kleinere der beiden verfügbaren Tiefen bei ±1 % im letzten gemeinsamen Snapshot des Vortags. Der Vergleichswert ist der Median gültiger Signaltiefen früherer Tage, mindestens fünf Werte. 193 Signale erreichen ihn, 401 liegen darunter, 38 sind nicht klassifizierbar. Der separate Kontolauf nur oberhalb oder am Median belegt Plätze neu. Alle fünf Varianten sind dann im Gesamtstress negativ (−548,93 bis −473,51 USDT). In der ungefilterten Referenz entfallen +599,95 USDT auf 15 Longs unter dem Median und −146,86 auf zwölf Longs ab Median. Das Archiv misst keine tatsächliche Ausführungsqualität zum Einstieg.

## Reproduktion und Grenzen

M15.70 mit 507 Kontrakten aus der gemeinsamen Altersstichprobe. Tag 7 gefilterter Short, Tag 30 Long bei 20-Tage-Ausbruch sonst Short. Historie bis November 2026, letzter Einstieg am 10. September. Überlebensverzerrung und wiederholte Nutzung der Daten möglich. 5.000 USDT, vier Plätze à 250, 120 Stunden, 10 % Nettostopp mit Lückenrisiko. 7 Basispunkte je Seite inklusive modellierter Slippage. Gesamtstress kombiniert 14 Basispunkte, weitere 50 bei Stopps, Ausschluss der Einstiege 2025 und Entfernung der fünf besten positiven UTC-Einstiegswochen. Separater Test ohne beste 5 % der Trades, aufgerundet und ohne Nachbelegung. 5.000 gepaarte zirkuläre Vierwochenblöcke einschließlich Leerwochen, Seed 1520. Korrektur für zwei Hauptvergleiche dieser Runde.

Mit NumPy, pandas, den M15.70-Basisarchiven und der eingefrorenen M15.60-Auswahl aus scripts/m1575 ausführen.

    python run75.py .. ../raw85 ../raw90 ../raw1550
    python -m unittest discover
