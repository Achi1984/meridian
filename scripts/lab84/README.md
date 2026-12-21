# Wie abhängig ist das Ergebnis von einem einzelnen Tag?

[Hauptstudie und Methoden](RESULTS.md) · [552 Varianten](paired.csv) · [Dashboard](https://github.com/Achi1984/meridian/blob/v12-reversal-board/Dashboard.md)

Die folgenden Summen beziehen sich auf das zweite Fenster von 18 Tagen, pro Signal 1.000 USDT nominal. Die Handelskosten sind verdoppelt, Funding bleibt unverändert. Der beste UTC-Einstiegstag wird für jede Zeile separat entfernt. Der Vorteil der längeren Haltedauer über alle Märkte hängt stark von einem Tag ab.

| Gruppe | Minuten | Stress netto | Ohne besten Tag |
|---|---:|---:|---:|
| 46 Märkte | 240 | -473.09 | -1189.74 |
| 46 Märkte | 360 | -841.29 | -1702.82 |
| 46 Märkte | 480 | 903.02 | -555.60 |
| Fünf Coins | 240 | 634.57 | 386.14 |
| Fünf Coins | 360 | 746.06 | 384.74 |
| Fünf Coins | 480 | 859.64 | 472.64 |

Zur Reproduktion nach dem PYTHONPATH-Export der Hauptstudie `python3 scripts/lab84/sensitivity.py final.zip` ausführen.
