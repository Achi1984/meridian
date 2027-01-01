# BTC141–150 · Hält die Umkehr nach Liquidationsmeldungen an?

[Vorabregeln #3619](https://github.com/Achi1984/meridian/issues/3619) · [Gruppen](summary.csv) · [Hauptlauf](h240.csv) · [Gleiche Startzeiten](matched.csv)

**Entscheidung** · Kein Einsatz. Das Vierstundenkonto verliert in allen drei Jahren. Fallendes Open Interest und günstiges letztes Funding zeigen zusammen 2026 bei elf Fällen +0,08 USDT. Ohne den besten Fall bleiben −0,41 USDT, bei doppelten Kosten −0,65 USDT. In den Vorjahren verlor diese Gruppe 2,59 und 1,79 USDT. Keine nachträgliche Auswahl unter den abhängigen Teilgruppen.

## BTC141–144 · Kalender

481 Signale aus BTC140 auf 35 Monatsersten. Die Stichprobe enthält keine durchgängige Beobachtung der übrigen Tage. Die Richtungsregel bleibt unverändert. Eintritt zur Eröffnung Minute 20 UTC. Kein überlappendes Engagement. Neue Einstiege müssen strikt nach dem vorherigen Ausstieg liegen. Der Ausstieg darf auf den Folgetag fallen. Das erste Signal eines neuen Monatsersten liegt stets nach dem vorherigen Ausstieg.

| Dauer | Alle Termine | 2026 bis November | Endwert 2026 in USDT |
|---|---:|---:|---:|
| 35 Minuten | 481 | 147 | 992,67 |
| 2 Stunden | 226 | 72 | 997,88 |
| 4 Stunden | 149 | 48 | 997,13 |
| 12 Stunden | 68 | 22 | 999,92 |

Je 1.000 USDT, 1 % Margin insgesamt, 3×, 11 bp je Seite inklusive Slippage. Stress 22 bp. Unterschiedliche Zahl der Einstiege beeinflusst die Gesamtkosten. Für den nachträglichen Zeitvergleich verwendet matched150.py die 68 Startzeiten des längsten Laufs für jede Dauer. 35 Minuten stimmen in beiden Kostenfällen mit BTC140 überein.

## BTC145–148 · Finanzierung und OI

Alle 481 Termine haben zwei gültige Binance-USD-M-Messungen. down ist ein strikter Rückgang der offenen BTCUSDT-Kontrakte von Minute 05 bis 15. favorable bedeutet, dass die letzte vor Minute 15 angesetzte Rate die Position begünstigen würde. Die rechtzeitige Zustellung der archivierten Messungen wird angenommen. Die Gruppen zerlegen den vorab bestimmten Kalender ohne Nachrücken.

Abgerechnet werden die realisierten achtstündlichen Fundingraten nach Einstieg bis einschließlich Ausstieg. Zeitversatz zum vollen Stundenraster höchstens eine Minute. Markpreis der entsprechenden Fünfminuteneröffnung als Näherung. Ein positiver carry belastet Long. 2026 enthielt der Hauptlauf 23 Zahlungstermine. Der Nettobeitrag zum Endwert betrug +0,0066 USDT. Markpreis-Stress mit vereinfachter 0,5-%-Erhaltungsgrenze wie BTC121. floor11 und floor22 speichern den niedrigsten preisabhängigen Term der Deckungsprüfung inklusive bis dahin angefallenem Funding. Keine simulierte Liquidation im Taker-Lauf.

## BTC149–150 · Reproduktion

Im Paket auf #3617. Python 3.11+, pandas, NumPy und curl. Leere Caches laden öffentliche Binance-Archive inklusive Prüfsummen. Der letzte Schritt ist optional mit carry_ref.py von [Copilot #3623](https://github.com/Achi1984/meridian/pull/3623) Stand 0b369ec5a978f2e40e6f6a3226cbe6e9e2409b2f im PYTHONPATH. Die Fundingbeträge aller 924 Horizontfälle stimmten überein.

```sh
python sources150.py
python horizon150.py
python matched150.py
python report150.py
python -m unittest
python -c 'from carry_ref import carry; from horizon150 import build; build(carry)'
```
