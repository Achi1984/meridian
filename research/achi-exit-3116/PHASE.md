# Gewinnsicherung nach Marktphase · #3119

Lokaler Mechaniktest mit Python 3.10+ über `python3 -B -m unittest` und `python3 -B phase.py`. Alle sechs Preiswege aus #3118 werden jeweils mit allen sechs künstlichen Indexwegen kombiniert. Die 36 Paarungen pro Kostenstufe teilen dieselben Eingaben und sind keine unabhängigen Marktbeobachtungen.

Zum Schluss der Periode i liegt der separate Index bis i−1 vor. Ab der vierten Periode gilt für die Veränderung zwischen i−3 und i−1 die feste Einteilung ab +1 % aufwärts und bis −1 % abwärts, dazwischen seitwärts. Fehlende oder ungültige Daten im Dreierfenster ergeben „unbekannt“. Die Schwellen sind Testannahmen. Das Modell bildet den produktiven Marktbericht der App nicht nach.

Ein Rückgang von 5 % vom bisherigen Hoch aus Einstieg und Schlusskursen löst den Verkauf aus. Nur wenn das Hoch mindestens 10 % über dem Einstieg liegt und der Index abwärts zeigt, verengt sich die Schwelle dauerhaft auf 2 %. Bei fehlendem Index bleibt die bisherige Schwelle erhalten. Ausführung zur nächsten Eröffnung samt Kurslücke, spätestens zur neunten Eröffnung. Einstieg, Kosten und Einschränkungen wie in [#3118](README.md).

| Netto je 1.000 im Mittel über sechs Preiswege | Einfache Kosten | Doppelte Kosten |
|---|---:|---:|
| Referenz mit 5 % Abstand | 51,40 | 46,15 |
| Referenz mit Verengung ab +10 % | 38,13 | 32,95 |
| Index steigt, stagniert oder fehlt, jeweils | 51,40 | 46,15 |
| Index fällt oder erholt sich nach Rückgang, jeweils | 38,13 | 32,95 |
| Index fällt spät | 54,71 | 49,45 |

Der Vorteil bei spätem Indexrückgang kommt ausschließlich aus dem Umkehrbeispiel. Ohne dieses Beispiel gibt es in diesem Vergleich keinen Unterschied zur 5-%-Referenz. Beim früh fallenden Index führt die Kurslücke zu −108,96 statt −89,15 bei doppelten Kosten. Kein Nachweis eines Marktvorteils und keine Handelsfreigabe.

Bei gleicher Gewichtung aller 36 Paarungen pro Kostenstufe ändert sich der Ausstiegszeitpunkt gegenüber dem 5-%-Stopp siebenmal. Auf Cent gerundet verbessern sich drei Ergebnisse, vier verschlechtern sich. Bei doppelten Kosten beträgt das mittlere Netto 42,30 statt 46,15 je 1.000. Die Gewichtung ist willkürlich. Die Phasenregel bleibt ein Experiment.
