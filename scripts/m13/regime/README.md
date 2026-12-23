# M13.16 bis M13.20 · Risiken während offener Shorts

[Vorabregeln #2352](https://github.com/Achi1984/meridian/issues/2352) · [Kontomodell](../risk/README.md) · [Richtungswechsel](switch.md) · [Referenzauftrag #2353](https://github.com/Achi1984/meridian/issues/2353)

**Keine Variante erfüllt die Kriterien.** Diese historische Untersuchung mit Daten bis einschließlich November 2026 verändert keinen Bot. Die Marktphase wurde nach Kenntnis der früheren Ergebnisse gewählt. Sämtliche Resultate sind explorativ. 2027 bleibt reserviert.

## M13.16 und M13.20 · Konto mit 1.000 USDT

Je Faktorgruppe teilen sich die Positionen ein Konto. Basis wie #2351 mit 549 Tag-60-Shortsignalen, Volatilitätsstopp, maximal 120 Stunden, drei Plätzen und Korrelationsgrenze. M erlaubt neue Einstiege nur bei einem BTC-Rückgang von mehr als 5 % über 30 Tage anhand täglicher Eröffnungskurse bis zum Vortag. S ist der vollständige Squeeze-Ausstieg. P nimmt einmal die Hälfte vom Markt. Alle Beträge in USDT. Stress verdoppelt die Kosten von 10 auf 20 Basispunkte je Seite und entfernt dann die fünf besten positiven Einstiegswochen ohne Neuverteilung.

| Modus | Trades | Netto | Max. Rückgang | Schlechtester Trade | Doppelte Kosten | Stress |
|---|---:|---:|---:|---:|---:|---:|
| Basis | 384 | +22,92 | 9,30 % | −8,32 | +5,85 | −97,95 |
| M | 114 | +35,77 | 6,21 % | −6,67 | +15,88 | −89,80 |
| S | 408 | −51,11 | 10,07 % | −7,89 | −64,15 | −128,37 |
| P | 384 | +1,78 | 8,26 % | −8,07 | −11,97 | −91,74 |
| MS | 123 | −49,01 | 6,51 % | −5,17 | −50,06 | −84,38 |
| MP | 114 | +48,74 | 4,97 % | −6,79 | +39,55 | −50,46 |
| SP | 408 | −31,35 | 8,60 % | −7,84 | −52,09 | −119,63 |
| MSP | 123 | +5,90 | 4,36 % | −5,17 | −3,07 | −60,48 |

MP hatte 162 zulässige Signale und 114 Einstiege, davon 41 mit Teilverkauf. Bei separatem Start bis Ende 2023 nur 22 Trades und −1,20 USDT, ab 2024 dann 92 Trades und +49,99 USDT. Das verfehlt die Mindestzahl von 50 Trades im ersten Block. Schon ohne die fünf besten Wochen bei einfachen Kosten blieben −43,97 USDT. 16 Trades überschritten das geplante Risiko. Die geringere Handelsaktivität der M-Varianten beeinflusst den Drawdown. Die Ergebnisse sind nicht auf identische Zeit im Markt skaliert.

In paired.csv beträgt der MP-Mehrertrag +25,81 USDT gegenüber der Basis. Das für sieben Vergleiche korrigierte Intervall reicht von −206,57 bis +244,39 USDT. Alle sieben Differenzintervalle umfassen null. Gepaarte zirkuläre Vierwochenblöcke aus 262 Einstiegswochen einschließlich Nullwochen, 10.000 Ziehungen, Seed 1320, Perzentile 0,025/7 und 1−0,025/7. Die Stichproben ordnen Wochen neu, ohne dabei Kontopfade neu zu simulieren. Kein Ausgleich für frühere Studien oder Regimewechsel.

## M13.17 und M13.19 · Ausführung

Der Alarm prüft jede abgeschlossene Minute ab der 30. Minute. Er verlangt mindestens 3 % Anstieg in 15 Minuten, eine höhere Rendite der letzten fünf Minuten als der fünf davor, mindestens doppelten Quote-Umsatz gegenüber dem vorhergehenden positiven 15-Minuten-Fenster und mindestens 60 % aggressive Käufe im aktuellen 15-Minuten-Umsatz. Das ist ein Näherungswert für Kaufdruck. Tatsächliche Liquidationen und laufendes Open Interest liegen nicht vor.

P schließt die Hälfte beim ersten Schlusskurs mindestens eine ursprüngliche Stoppdistanz unter dem Einstieg. S und P werden jeweils am Open der übernächsten Minute ausgeführt. Eine volle Minute bleibt für Reaktion. Volatilitätsstopp und Zeitablauf gehen bei Gleichzeitigkeit vor, S vor P. Bei P bleibt der erste Teilgewinn oder Verlust in der Equity, die zweite Hälfte erhält fortan nur halbes Funding und benötigt halbe laufende Margin. Gebühren fallen auf beide tatsächlichen Exitvolumina an. Das ursprüngliche Risikobudget bleibt bis zum Endausstieg gebunden.

Die isolierte S-Regel senkte den Anteil der Budgetüberschreitungen von 13,80 auf 9,31 %. Bei BLUR kam weiterhin der Stopp zuerst. Nachträgliche Diagnose in attribution.csv mit identischem Einstieg und Nominal, ohne Neuverteilung. Von 146 vorzeitigen S-Ausstiegen halfen 76. Zusammen ergaben diese 146 Trades −22,04 statt +56,75 USDT beim ursprünglichen Ausstieg. Bei den 65 Fällen mit steigendem Open Interest am Vortag betrug die Differenz −68,15 USDT. Eine neue Regel wurde daraus nicht abgeleitet. Durch veränderte Belegung und Größen weichen Portfoliodifferenzen von dieser Zerlegung ab.

## Reproduktion

Python 3.12, NumPy 2.3.5 und pandas 2.2.3. Im Verzeichnis regime mit den archivierten Eingaben aus #2348 und events2329.csv aus #2329 wie in #2351. Actions-Artefakte können ablaufen.

- python portfolio.py DATEN schreibt accounts.csv mit 48 Läufen und paired.csv sowie die acht vollständigen Journale bei einfachen Kosten. Die vollständige Basis und die beiden separaten Zeitblöcke werden jeweils bei beiden Kostensätzen mit #2351 abgeglichen.
- python switch.py DATEN berechnet M13.18 separat. Fehlende Minutendaten für Tag 90 verhindern die Übertragung in die gemeinsame Kontosimulation.
- python attribution.py DATEN rechnet den isolierten Ausstiegseffekt nach. python -m unittest prüft Grenzfälle und Journale. Die 2.058 Journalzeilen sind überlappende Simulationen.
- python settle.py DATEN vergleicht die modellierten Gebühren und das Funding mit den Zahlungszeitpunkten. Bei 2.058 Einträgen einschließlich 313 Teilausstiegen stimmten die Beträge überein. Alle 13 Ergebnisdateien waren bei zweiter Ausführung byteidentisch.

## Gegenprüfung

Der erste Referenzlauf wertete den Kaufanteil nur in der letzten Minute aus. Bei 219 der 549 Rohpfade ergab das andere Alarmzeitpunkte oder einen anderen Alarmstatus. Diese Interpretation wurde verworfen. Der Kontotest verwendete durchgehend den vorab bestimmten Umsatzanteil über 15 Minuten.

Die korrigierte unabhängige Referenz aus Claude-Lauf 51444448184 liegt unter independent. Alle 12 synthetischen Referenztests bestanden. Für sämtliche 549 Pfade stimmen die beiden Ausführungsindizes einschließlich ausbleibender Signale vor Anwendung des Stopps überein. Das prüft die Trigger, keine unabhängige Reproduktion der gesamten Kontoführung. Reproduktion mit python -m unittest discover -s independent und python portfolio.py DATEN independent.
