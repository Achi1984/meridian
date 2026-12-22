# V12.79–82 · Reversal mit identischen Einstiegen

Die feste Haltedauer von 480 Minuten hat im zweiten Fenster den höchsten Gesamtertrag, im ersten den größten Verlust der drei festen Regeln. [Ohne den besten Einstiegstag](README.md) fällt die 480-Minuten-Summe bei doppelten Handelskosten im zweiten Fenster ins Minus. Die zusätzlichen Ausstiege schwächen das 480-Minuten-Ergebnis im zweiten Fenster. Für eine Umstellung fehlt ein unabhängiger Vorwärtstest.

## V12.79 · Eigenschaften vor dem Einstieg

Median der Coin-Mediane aus dem ersten Fenster. ALGO, ICP, ENA, ETC und LTC wurden bereits mit Kenntnis beider Fenster ausgewählt. Die Unterschiede sind beschreibend. Volumen und Schwankung liegen eng beieinander. Der Rücksetzer war für die fünf meist geringer. Daraus folgt keine belastbare Handelsregel.

| Merkmal | Fünf beobachtete Coins | Übrige 41 |
|---|---:|---:|
| Signale pro Coin | 10.00 | 15.00 |
| ATR14 relativ zum Schlusskurs (%) | 0.94 | 0.95 |
| Volumen relativ zum Median der 96 vorherigen Kerzen | 3.06 | 3.00 |
| Rückgang vom Hoch der Signalkerze bis Schluss (%) | 0.84 | 0.98 |
| Rendite der letzten 24 Stunden (%) | 0.21 | 0.59 |

## V12.80–82 · Nettosummen in USDT

Alle 46 Märkte, davon 45 mit Signalen im zweiten Fenster. Jede Regel erhält dieselben 837 Einstiege im ersten und 473 im zweiten Fenster. Davon entfallen im zweiten Fenster 54 auf die fünf beobachteten Coins. Stress verdoppelt Gebühren und Slippage bei identischen Ausführungen. Die letzten beiden Spalten beziehen sich auf die fünf im zweiten Fenster.

| Min. | Regel | 42 Tage | 18 Tage | Stress 18 Tage | Fünf | Fünf Stress |
|---:|---|---:|---:|---:|---:|---:|
| 240 | fixed | -1549.34 | 189.70 | -473.09 | 710.72 | 634.57 |
| 240 | protect | -1655.70 | -124.00 | -786.57 | 447.75 | 371.79 |
| 240 | cap | -1165.57 | -306.29 | -968.74 | 360.93 | 285.02 |
| 240 | both | -1326.46 | -506.01 | -1168.32 | 237.75 | 161.93 |
| 360 | fixed | -1600.92 | -178.75 | -841.29 | 822.29 | 746.06 |
| 360 | protect | -1362.17 | 58.91 | -603.79 | 660.52 | 584.40 |
| 360 | cap | -1145.43 | -1255.99 | -1917.77 | 501.31 | 425.30 |
| 360 | both | -1120.23 | -1012.95 | -1674.90 | 343.95 | 268.06 |
| 480 | fixed | -2772.50 | 1566.77 | 903.02 | 935.94 | 859.64 |
| 480 | protect | -2359.00 | 713.40 | 50.24 | 676.56 | 600.43 |
| 480 | cap | -1577.50 | 233.19 | -429.63 | 570.35 | 494.30 |
| 480 | both | -1314.11 | -528.85 | -1191.14 | 293.15 | 217.30 |

### Feste Ausstiege im zweiten Fenster

| Coin | Trades | 240 Min. | 360 Min. | 480 Min. |
|---|---:|---:|---:|---:|
| ALGO | 16 | 408.41 | 323.05 | 329.35 |
| ICP | 5 | 38.21 | -1.51 | 41.49 |
| ENA | 14 | 95.90 | 290.60 | 299.58 |
| ETC | 9 | 92.59 | 75.51 | 109.14 |
| LTC | 10 | 75.62 | 134.64 | 156.38 |

## Methode und Grenzen

Archiv 17409008188 (SHA-256 `5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe`) vom 22.10. bis 20.12.2026 UTC. Die ersten 100 Viertelstunden dienen als Vorlauf. Kalibrierung bis einschließlich 02.12., anschließende Auswertung ab 03.12. Trades mit unvollständigem 480-Minuten-Horizont bleiben in allen Varianten außen vor. Keine Wiederanlage vor Ablauf von 480 Minuten. Damit entfallen einige Einstiege der früheren 240-Minuten-Studie. Die Ergebnisse sind Summen paralleler Signale mit je 1.000 USDT nominal und keine Kontorenditen.

Je Seite 0,07 % inklusive angenommener Slippage. Funding aus historischen Raten zum Kerzenöffnungskurs als Näherung nach Einstieg bis einschließlich Ausstieg. Positive Fundingwerte sind Kosten. Nur abgeschlossene Kerzen lösen Signale aus. Ausführung zur nächsten Eröffnung. Gaps können die Verlustschwelle überschreiten.

Je Coin und Haltedauer zählen nur Gewinner der festen Regel im ersten Fenster für die Schwellen. protect aktiviert sich ab dem Median ihres höchsten Netto-Schlussgewinns und reagiert bei Rückgabe der Hälfte. cap reagiert beim 80. Perzentil ihres größten zwischenzeitlichen Netto-Schlussverlusts. Beide Größen sind nichtnegativ und werden mit fünf zusätzlichen Beobachtungen zu 2 % bzw. 3 % gewichtet, mindestens 0,5 %. Bei fehlenden Gewinnern gelten 2 % und 3 %. both nutzt den ersten Auslöser. fixed wartet auf das Zeitlimit. Schwellen bleiben im zweiten Fenster eingefroren.

[Alle 552 Varianten](paired.csv) · [Merkmale](traits.csv). train bezeichnet die Kalibrierung. Die übrigen Ergebnisfelder betreffen das zweite Fenster. saved zählt vermiedene Verluste, harmed geschmälerte Gewinner und delta_losses die Nettoänderung ursprünglicher Verluste gegenüber fixed bei gleicher Dauer. Bei test_n gleich null gibt es keine Beobachtung.

## Reproduktion

```sh
export PYTHONPATH=scripts/lab84:scripts/alt240:scripts/reversal240:scripts:scripts/v12
python3 -m unittest discover -s scripts/lab84
python3 scripts/lab84/research84.py final.zip
```
