# M15.66–70 · Frühe Ausstiege und Long-Ausbrüche

24.12.2026 · [Vorabplan #2504](https://github.com/Achi1984/meridian/issues/2504) · [Claude #2505](https://github.com/Achi1984/meridian/issues/2505) · [Datenlauf](https://github.com/Achi1984/meridian/actions/runs/51678727869) · [36 Läufe](runs.csv) · [Kennzahlen](summary.csv)

**Entscheidung** Keine Freigabe. Die gestaffelte Gewinnmitnahme liefert den höchsten Stressrest, die Richtungswahl den höchsten Nettogewinn. Alle drei Vergleichsintervalle umfassen null. Es fehlt eine unabhängige Bestätigung. Der Datenbestand wurde bereits mehrfach untersucht und erfordert Historie bis Tag 90, was die Auswahl verzerren kann. Historische Daten bis November 2026, letzter Einstieg am 10. September. 2027 bleibt reserviert.

## M15.66 · Warum der bisherige Schutz unterschiedlich wirkte

[Zuordnung](attribution.csv) · [Zerlegung](effects.csv). Im Jahr 2025 verbesserten acht Ausstiege das D30-Netto um 322,14 USDT. Sechs vermiedene Stopps trugen 265,07 bei. Zwei nachgerückte Trades kosteten 9,89. Von +312,25 blieben ohne den größten Beitrag GRIFFAIN noch +191,10. Im vergleichbaren Zeitraum Januar bis August lag der Vorteil bei +190,80, ohne GRIFFAIN bei +69,65.

Im verfügbaren Teil von 2026 blieben alle drei Änderungen innerhalb Januar bis August. ZKP vermied einen Stopp (+17,18), OPN und O verkürzten Gewinne (−29,16 und −4,49). Netto −16,47. Drei Ausstiege reichen für eine Zuordnung der Differenz, aber nicht für eine kausale Aussage zur Marktphase.

## M15.67 · Beschleunigung, offenes Interesse und Umsatz

Nur für 97 D30-Signale mit bekanntem abweichendem OKX-Start vor Einstieg. Am Stundenbeginn ab h6 muss die Rendite der letzten drei Stunden mindestens 5 % und höher als in den drei Stunden davor sein. Binance-OI muss über drei Stunden fallen (15 Minuten Verzögerung) und der USDT-Umsatz der letzten drei abgeschlossenen Stunden über den vorigen drei liegen. Kein Fundingfilter im Signal. Ausstieg Folgeopen, Stopp zuerst. Fehlende Werte lösen keine Warnung aus. [Abdeckung](coverage.csv) über die gesamten potenziellen Fenster mit 10.957 von 10.961 nutzbaren Prüfungen, alle Entscheidungen mit Claude-Referenz abgeglichen. Stunde 120 codiert reguläres Ende.

31 statt 13 ausgeführte Warnungen. Im Teiljahr 2026 stammen +73,11 Differenz aus EDGE (+29,87), OPN (+29,16), TRIA (+8,69) und ARX (+5,38), jeweils vor Rundung summiert. Insgesamt −60,11. Gepaarte Differenz pro Woche −0,23 USDT, 95-%-Intervall −1,89 bis +1,26.

## M15.68–70 · Vergleich

| Variante | Trades | Netto USDT | Max. Rückgang | Teiljahr 2026 | Gesamtstress | Ohne beste 5 % der Trades |
|---|---:|---:|---:|---:|---:|---:|
| D30 bisher |466|1776,88|9,94 %|70,19|−254,23|−422,58|
| D30 dynamisch |466|1716,78|9,91 %|143,30|−264,34|−372,99|
| M15.57 Mischung |554|2736,59|7,91 %|−0,11|41,86|−88,06|
| Teilausstiege |554|2387,06|7,27 %|38,73|153,96|500,15|
| Long separat |31|552,82|4,41 %|57,63|−296,56|38,31|
| Richtungswahl |554|3211,08|7,18 %|139,39|31,13|−40,85|

- M15.68 schließt jeweils ein Drittel am nächsten Open nach einem Open mindestens 10 bzw. 20 % unter Einstieg. Der Rest behält die bisherigen Regeln. Der Platz bleibt bis zum letzten Ausstieg belegt. 158 Trades mit einer und 90 mit zwei Teilrückkäufen. Die Differenz zur Mischung beträgt −1,33 USDT pro Woche (−4,42 bis +1,22).
- M15.69 kauft am Tag 30, falls das Open des Vortags die 20 vorherigen Tagesopens übertraf. Die fünf besten Trades liefern 80,23 % der positiven Einzelgewinne. Nur 31 Trades.
- M15.70 ersetzt in M15.57 bei diesem Ausbruch den D30-Short durch einen Long. 527 Shorts und 27 Longs teilen sich dieselben Plätze. Mehrertrag pro Woche +1,81 (−1,85 bis +6,37). Beide Zusatzvergleiche sind explorativ. Gestaffelte Ausstiege und Richtungswahl wurden getrennt getestet.

## Reproduktion

5.000 USDT, vier Plätze à 250, Priorität wie M15.57, höchstens 120 Stunden, 10 % Nettostopp mit Lückenrisiko, 7 Basispunkte je Seite inklusive modellierter Slippage, historische Fundingabrechnung. Stress kombiniert 14 Basispunkte, 50 zusätzliche Basispunkte bei Stopps, Ausschluss der Einstiege 2025 und Entfernung der fünf besten positiven UTC-Einstiegswochen. Separater Gewinnertest ohne Nachbelegung. Gepaarte zirkuläre Vierwochenblöcke einschließlich Leerwochen, 5.000 Ziehungen, Seed 1520.

Für raw1570 in einem eigenen Ordner mit jobs.csv und fetch70.py je Index 0 bis 7 python fetch70.py INDEX ausführen und gegen archive.sha256 prüfen. Die restlichen Archive entsprechen M15.60. Aus scripts/m1570 mit NumPy und pandas ausführen.

    python run70.py .. ../raw85 ../raw90 ../raw1550 ../raw1560 ../raw1570
    python -m unittest discover
