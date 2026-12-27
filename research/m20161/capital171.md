# M20.171–175 · Anteil der Rotation erhöhen?

**Keine Freigabe.** Die höhere Gewichtung der Rotation verschlechtert den maximalen Rückgang in allen vier Fällen. Bei 14 Basispunkten je Seite bringt sie im jüngeren Fenster 18,11 USDT mehr, kostet im frühen Fenster aber 40,07 USDT. Beide Stressrechnungen fallen früh negativ aus.

| Fenster UTC | bp je Seite | Netto 50/50 | Netto 40/60 | DD 50/50 | DD 40/60 | 40/60 ohne Top 5 Wochen | 40/60 ohne Top 5 Einstiege |
|---|---:|---:|---:|---:|---:|---:|---:|
| 29.01.22–31.12.23 | 7 | −37,73 | −75,22 | 17,93 % | 20,66 % | −278,71 | −404,63 |
| 29.01.22–31.12.23 | 14 | −100,34 | −140,41 | 20,34 % | 23,36 % | −328,55 | −458,62 |
| 29.01.24–30.11.26 | 7 | 912,18 | 932,14 | 9,08 % | 10,23 % | 439,93 | 618,49 |
| 29.01.24–30.11.26 | 14 | 797,55 | 815,65 | 10,06 % | 10,97 % | 337,78 | 504,63 |

**171–172.** Je 1.000 USDT Startkapital. Grundlage ist die [cash-Variante aus M20.61](../m2061/comparison.csv). Nur das erste Konto hält ALGO. Die Rotation ohne ALGO setzt maximal die Hälfte ihres Teilbudgets je Einstieg ein. Sie verfügt zu Beginn über maximal 250 bzw. 300 USDT vor Einstiegskosten. Freies Guthaben bleibt unverzinst. Diese Trennung erklärt die abweichenden Werte gegenüber dem Ausgangspaar mit ALGO in beiden Konten.

**173.** Kapitalanteile in der Reihenfolge ALGO/Rotation. Beim Wechsel von 50/50 auf 40/60 werden die vorhandenen Nominale und Zahlungsströme mit 0,8 bzw. 1,2 multipliziert. Keine jährliche Rücksetzung, keine Umbuchungen, keine neuen Signale. Die lineare Rechnung erlaubt Bruchteile der ursprünglichen Lose. Handelbarkeit bei neuen Mindestgrößen bleibt offen. Die [Ergebnistabelle](capital171.csv) erfasst Ausführungskosten und signiertes Funding, positiv bei Gutschriften.

**174.** Gemeinsamer maximaler Rückgang einschließlich offener Positionen auf dem 15-Minuten-Raster. Im frühen Fenster fehlt ein Bewertungspunkt. Getrennte Abzüge der fünf besten positiven UTC-ISO-Verkaufswochen und der fünf besten positiven Einstiege, jeweils ohne Neuberechnung der Größen. Teilverkäufe eines Einstiegs zählen zusammen.

**175.** Je Fall muss 40/60 die Referenz netto übertreffen, regulär und nach beiden Abzügen positiv bleiben und weniger als 15 % Rückgang zeigen. Die Spalte passed bewertet nur die Verbesserung gegenüber der Referenz, deshalb steht bei 50/50 immer False. Nur zwei von vier Fällen bestehen.
