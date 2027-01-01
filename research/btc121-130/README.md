# BTC121–130 · Gegenposition nach Rückfall

[Vorabregeln #3600](https://github.com/Achi1984/meridian/issues/3600) · [Körbe](baskets.csv) · [Alle Ergebnisse](results.csv)

**Entscheidung** · Kein Einsatz. Das Signal verliert 2026 bei allen Hebeln. Die bekannten Jahre sind keine unabhängige Bestätigung. Auch die alternative Coin-Auswahl bleibt dokumentiert. Die Teilgruppen und Hebel sind abhängige Vergleiche, ohne Signifikanzanspruch.

## BTC121–125 · Regel und Zeitfolge

BTC81-Kalender, 122 Signale, 121 vollständige Ereignisse. Markpreislücke 26.06.2026 weiter ausgeschlossen. Die BTC-Eröffnung um 04:00 UTC liegt auf oder zurück hinter dem Extrem der vorherigen 20 Tageseröffnungen. Nur dieser Zustand löst die Aktion aus. Eine vorherige Rückkehr mit anschließend erneutem Ausbruch reicht nicht. Der spätere Ausgang nach 72 Stunden ist keine Bedingung.

hold eröffnet die drei relativ stärksten Altcoins in Ausbruchsrichtung um 00:20. cut schließt diese bei Rückfall um 04:05, sonst wie hold an Tag 3 um 00:20. counter eröffnet bei Rückfall separat um 04:05 in Gegenrichtung und endet an Tag 3 um 00:20. bottom verwendet dafür die unteren drei derselben Rangfolge von 00:15. Keine Auswahl mit späteren Informationen. side bezeichnet die Handelsrichtung, 0 beide zusammen. a,b,c sind Nettomarginrenditen in der Reihenfolge names.

| Zeitraum | Gegenposition | Positive Körbe | Untere drei | Halten | Früher Ausstieg |
|---|---:|---:|---:|---:|---:|
| 2024 | +0,83 % | 6/8 | +1,26 % | +0,08 % | +1,09 % |
| 2025 | +0,35 % | 4/5 | +0,45 % | −1,45 % | −1,07 % |
| 2026 Jan–Nov | −0,20 % | 3/7 | −0,31 % | +0,89 % | +0,73 % |

## BTC126–130 · Belastung und Ausführung

Drei gleich große Positionen, insgesamt 3 % Nominal vom laufenden Konto. Bei 3×, 5× und 10× ergeben sich 1 %, 0,6 % und 0,3 % Margin. Die Tabelle zeigt 3× und 11 Basispunkte je Seite inklusive Slippage. Doppelter Kostensatz 22 bp. Historisches Funding plus vereinfachter Markpreis-Stress wie BTC81, bei Unterschreiten oder Erreichen der modellierten Erhaltungsgrenze Verlust der jeweiligen Margin. Identisches Nominal bedeutet unterschiedliches Liquidationsrisiko. Verluste sind im Modell begrenzt. Keine garantierten Fills oder exakte Börsenliquidation. Drawdown nach abgeschlossenen Körben.

2026 Long nach Rückkehr über oder auf Unterstützung 1/2 positiv, −0,09 %. Short nach gescheitertem Anstieg 2/5, −0,12 %. Mit doppelten Kosten beide zusammen −0,25 %. Alle 3.258 Einzelabrechnungen einschließlich Varianten stimmten mit [Copilot #3604](https://github.com/Achi1984/meridian/pull/3604) Stand 9375e486d7f163612a0b24c31bbcbae12d198696 überein.

Im Paket auf #3592 mit Python 3.11+, pandas, NumPy und curl. Leere Caches laden die archivierten Marktdaten gemäß BTC81. Optional den letzten Befehl mit leg_ref.py im PYTHONPATH ausführen.

```sh
python study130.py
python report130.py
python -m unittest
python -c 'from leg_ref import settle; from study130 import run; run(settle)'
```
