# V12.105–108 · 24 Monate Reversal nach Kosten

Binance USD-M, 01.12.2024 bis 30.11.2026 UTC. Pro Rechnung 5.000 USDT, höchstens fünf Long-Positionen zu je maximal 1.000 USDT. Korrelation ab 0,65 über 96 abgeschlossene Viertelstundenrenditen sperrt neue Einstiege. Beide Jahre starten in den Einzelrechnungen separat mit 5.000 USDT. Der Zweijahreslauf ist durchgehend.

Taker kostet 0,07 % pro Seite inklusive angenommener Slippage. Maker kostet 0,02 % beim Einstieg und verlangt Durchhandel unter das Limit 0,05 % unter dem letzten Schluss. Queue verlangt zusätzlich 0,05 % Durchhandel. Bei sofort ausführbarem Limit am Open verfällt die Order, sonst spätestens nach 15 Minuten. Beide Modelle simulieren volle Ausführungen. Historische Orderbücher, Tickgrößen, Teilfüllungen und Latenz fehlen.

Alle Ausstiege erfolgen als Taker, spätestens nach 32 Kerzen ab Auftrag. Trail aktiviert ab +3 % auf Schlusskursbasis und verkauft nach 1 % Rücklauf vom höchsten Schluss zum nächsten Open. Volumenfilter bei mindestens 100.000 USDT in der Signalkerze und 10 Mio. USDT in den letzten 96 Kerzen inklusive Signal. Reale Spread- und Tiefenfilter sind nur im Vorwärtstest möglich.

Netto inklusive offener Positionen nach Ausstiegskosten und Funding ab dem ersten Termin nach Einstieg bis einschließlich Ausstieg, jeweils zum Open angenähert. Stress verdoppelt Handelskosten bei gleichen Ausführungen. DD misst den maximalen Rückgang in Prozent auf Viertelstundenschlüssen. Ohne Top 3 entfernt die größten positiven Abschlüsse ohne Neubelegung. Zahlen in USDT.

Rangquelle https://s3-ap-northeast-1.amazonaws.com/data.binance.vision · 863 geprüfte Kontrakte · 0 Fehler in den Rangdaten · 476 Märkte mit Intraday-Daten. Berücksichtigt werden USDT-Kontrakte mit ASCII-Symbol, vollständigem Vormonatsumsatz und näherungsweisem Ausschluss von Indizes, stabilen und gedeckten Werten. Die Ersatzliste bei fehlendem Archivindex ist rückblickend ausgewählt.

Die statische Auswahl vom 21.12.2026 ist rückblickend und hat eine Veraltungswarnung. Der zweite Korb verwendet Vormonatsvolumen im verfügbaren Archiv. Unvollständige Historien, fehlendes Funding und Ausschlüsse im geplanten Haltefenster können beide Vergleiche verzerren. Fehlende Monate und Lücken werden nicht aufgefüllt. Die Auswahl der stärksten Variante unter vielen Versuchen ist explorativ.

## Statische Top 50

| Einstieg | Volumen | Exit | Fills | Netto 24 M | Stress | DD % | Ohne Top 3 | Jahr 1 | Jahr 2 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| taker | off | fixed | 5862 | +9510.51 | +1292.16 | 30.06 | +7487.64 | +4284.30 | +5209.03 |
| taker | off | trail | 7265 | +3615.58 | -6479.25 | 52.22 | +2333.59 | +1067.04 | +2326.84 |
| taker | on | fixed | 5327 | +8900.44 | +1432.03 | 28.30 | +6593.12 | +3796.20 | +5192.86 |
| taker | on | trail | 6648 | +2190.97 | -6970.23 | 61.81 | +908.99 | +1103.44 | +1253.10 |
| maker | off | fixed | 5623 | +9484.88 | +4437.88 | 36.28 | +7421.15 | +3258.91 | +6221.05 |
| maker | off | trail | 6917 | +7010.94 | +820.62 | 52.26 | +5725.49 | +1980.16 | +4861.46 |
| maker | on | fixed | 5124 | +8747.28 | +4148.84 | 33.43 | +6551.28 | +3321.85 | +5499.19 |
| maker | on | trail | 6346 | +6051.51 | +358.53 | 48.62 | +4766.07 | +2478.55 | +3926.65 |
| queue | off | fixed | 5479 | +8583.90 | +3701.56 | 50.84 | +6520.17 | +2307.81 | +6374.41 |
| queue | off | trail | 6679 | +3078.40 | -2746.00 | 61.92 | +1792.96 | +98.72 | +2882.82 |
| queue | on | fixed | 5006 | +5429.67 | +960.14 | 43.73 | +3233.67 | +1926.46 | +3526.09 |
| queue | on | trail | 6135 | +1966.83 | -3431.06 | 62.95 | +681.38 | +807.99 | +1148.13 |

## Monatliche Volumenrangliste bis Rang 100

| Einstieg | Volumen | Exit | Fills | Netto 24 M | Stress | DD % | Ohne Top 3 | Jahr 1 | Jahr 2 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| taker | off | fixed | 3671 | -4999.00 | -7770.73 | 99.98 | -7048.11 | -4970.80 | +661.32 |
| taker | off | trail | 2530 | -4999.21 | -6163.51 | 99.99 | -5671.55 | -4990.37 | -3218.08 |
| taker | on | fixed | 6073 | -4946.18 | -8340.45 | 99.83 | -7102.18 | -4020.68 | -4887.80 |
| taker | on | trail | 2603 | -4999.02 | -6272.70 | 99.98 | -5671.35 | -4996.59 | -4889.46 |
| maker | off | fixed | 3127 | -4999.00 | -6434.48 | 99.98 | -7358.66 | -4999.00 | -3265.83 |
| maker | off | trail | 2101 | -4999.03 | -5735.15 | 99.98 | -5796.65 | -4999.03 | -3729.97 |
| maker | on | fixed | 2983 | -4999.61 | -6029.11 | 99.99 | -6648.89 | -4959.17 | -4976.01 |
| maker | on | trail | 2097 | -4999.06 | -5734.67 | 99.98 | -5791.91 | -4999.06 | -4592.41 |
| queue | off | fixed | 2647 | -4999.05 | -6121.63 | 99.98 | -6472.82 | -4999.05 | -4715.95 |
| queue | off | trail | 1999 | -4999.25 | -5676.35 | 99.99 | -5755.53 | -4999.25 | -2830.01 |
| queue | on | fixed | 3270 | -4999.22 | -6345.90 | 99.99 | -7140.97 | -4970.22 | -4986.89 |
| queue | on | trail | 1990 | -4999.03 | -5690.16 | 99.98 | -5755.31 | -4999.03 | -4825.14 |

## Monatliche Datenabdeckung

Je Monat mit mindestens einer Kerze / mit vollständigen Kerzen / ausgewählt. Funding separat geprüft.

| Monat | Top 50 | Volumen |
|---|---|---|
| 2024-12 | 32/32/50 | 100/100/100 |
| 2025-01 | 33/32/50 | 100/99/100 |
| 2025-02 | 33/33/50 | 100/100/100 |
| 2025-03 | 33/33/50 | 100/99/100 |
| 2025-04 | 35/33/50 | 100/99/100 |
| 2025-05 | 36/35/50 | 99/98/100 |
| 2025-06 | 35/35/50 | 100/100/100 |
| 2025-07 | 37/35/50 | 100/100/100 |
| 2025-08 | 37/37/50 | 100/100/100 |
| 2025-09 | 39/37/50 | 98/98/100 |
| 2025-10 | 40/39/50 | 98/98/100 |
| 2025-11 | 41/40/50 | 100/100/100 |
| 2025-12 | 41/41/50 | 99/99/100 |
| 2026-01 | 41/41/50 | 100/100/100 |
| 2026-02 | 41/41/50 | 100/100/100 |
| 2026-03 | 41/41/50 | 100/100/100 |
| 2026-04 | 41/41/50 | 99/98/100 |
| 2026-05 | 41/41/50 | 100/100/100 |
| 2026-06 | 42/41/50 | 100/99/100 |
| 2026-07 | 42/42/50 | 100/100/100 |
| 2026-08 | 42/42/50 | 99/99/100 |
| 2026-09 | 42/42/50 | 100/100/100 |
| 2026-10 | 42/42/50 | 100/100/100 |
| 2026-11 | 42/42/50 | 100/100/100 |
