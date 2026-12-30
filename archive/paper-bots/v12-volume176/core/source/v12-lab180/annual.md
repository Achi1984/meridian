# Meridian · V12.177 · Jahrestest

BTC, ETH und SOL auf Binance USD-M. Überlappende Zeiträume. Handelsplatz weicht vom Paperkonto ab.

Bis 2026-12-01 UTC exklusiv. Je 1.000 USDT, gleiche Startanteile. 25 % je Anteil, eine Position pro Markt. Stopp 1,5 %, maximal vier Stunden. Je Seite 5 bp Gebühr und 3 bp Slippage plus tatsächliche Fundingraten zum Kerzeneröffnungskurs. Stress verdoppelt Handelskosten bei gleichen Mengen. Ohne drei entfernt bis zu drei größte Nettogewinner.

V12.179 schließt bei positivem Netto zum nächsten Eröffnungskurs, wenn Taker und Buch gegen die Position drehen. Fehlende Messungen sperren gefilterte Einstiege. Die Kontrolle nutzt dieselben vollständigen Zeitpunkte.

Märkte · BTC, ETH, SOL

## 90 Tage

| Variante | Signale | Trades | Früh | Brutto | Kosten | Funding | Netto | Stress | Ohne drei | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Alle Ausbrüche | 1256 | 645 | 0 | +10.86 | 85.96 | -0.20 | -75.30 | -161.27 | -89.22 | 8.29 |
| Vollständige Daten | 1169 | 599 | 0 | +11.76 | 79.84 | -0.18 | -68.26 | -148.09 | -82.18 | 7.59 |
| Volumen + Buch + OI | 43 | 43 | 0 | -5.17 | 5.74 | -0.03 | -10.94 | -16.68 | -16.06 | 1.49 |
| Zusätzlich früher Ausstieg | 43 | 43 | 17 | -3.38 | 5.74 | -0.03 | -9.15 | -14.88 | -15.10 | 1.22 |
| Gegenrichtung Volumen + Buch + OI (explorativ) | 43 | 43 | 0 | +5.59 | 5.74 | +0.03 | -0.12 | -5.87 | -9.97 | 0.84 |

Vollständige Messpunkte und fehlende Buchwerte nach erstem Ausschlussgrund

| Markt | Vollständig | Dateifehler | Kein Paar | Veraltet | Zu wenige | Statisch | Spread |
|---|---:|---:|---:|---:|---:|---:|---:|
| BTC | 8061/8640 | 96 | 100 | 1 | 0 | 369 | 13 |
| ETH | 7759/8640 | 96 | 100 | 1 | 0 | 666 | 18 |
| SOL | 7931/8640 | 96 | 100 | 1 | 0 | 503 | 9 |

## 180 Tage

| Variante | Signale | Trades | Früh | Brutto | Kosten | Funding | Netto | Stress | Ohne drei | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Alle Ausbrüche | 2628 | 1335 | 0 | -35.83 | 178.00 | -0.66 | -214.48 | -392.48 | -231.28 | 21.86 |
| Vollständige Daten | 2541 | 1289 | 0 | -34.93 | 171.87 | -0.63 | -207.44 | -379.31 | -224.23 | 21.16 |
| Volumen + Buch + OI | 117 | 112 | 0 | -12.50 | 14.94 | -0.12 | -27.56 | -42.50 | -34.55 | 2.91 |
| Zusätzlich früher Ausstieg | 117 | 112 | 48 | -2.64 | 14.94 | -0.08 | -17.66 | -32.60 | -25.22 | 1.83 |
| Gegenrichtung Volumen + Buch + OI (explorativ) | 117 | 112 | 0 | +11.69 | 14.95 | +0.12 | -3.14 | -18.10 | -13.46 | 1.75 |

Vollständige Messpunkte und fehlende Buchwerte nach erstem Ausschlussgrund

| Markt | Vollständig | Dateifehler | Kein Paar | Veraltet | Zu wenige | Statisch | Spread |
|---|---:|---:|---:|---:|---:|---:|---:|
| BTC | 16701/17280 | 96 | 100 | 1 | 0 | 369 | 13 |
| ETH | 16399/17280 | 96 | 100 | 1 | 0 | 666 | 18 |
| SOL | 16571/17280 | 96 | 100 | 1 | 0 | 503 | 9 |

## 365 Tage

| Variante | Signale | Trades | Früh | Brutto | Kosten | Funding | Netto | Stress | Ohne drei | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Alle Ausbrüche | 5513 | 2772 | 0 | -36.77 | 369.56 | -0.98 | -407.30 | -776.86 | -424.77 | 42.78 |
| Vollständige Daten | 5357 | 2704 | 0 | -45.28 | 360.50 | -1.02 | -406.80 | -767.31 | -424.27 | 42.50 |
| Volumen + Buch + OI | 226 | 210 | 0 | -17.08 | 28.00 | -0.23 | -45.31 | -73.31 | -57.36 | 5.62 |
| Zusätzlich früher Ausstieg | 226 | 211 | 87 | -4.83 | 28.13 | -0.16 | -33.12 | -61.26 | -43.30 | 4.31 |
| Gegenrichtung Volumen + Buch + OI (explorativ) | 226 | 214 | 0 | +8.23 | 28.54 | +0.23 | -20.07 | -48.61 | -30.86 | 2.44 |

Vollständige Messpunkte und fehlende Buchwerte nach erstem Ausschlussgrund

| Markt | Vollständig | Dateifehler | Kein Paar | Veraltet | Zu wenige | Statisch | Spread |
|---|---:|---:|---:|---:|---:|---:|---:|
| BTC | 34141/35040 | 96 | 100 | 296 | 0 | 394 | 13 |
| ETH | 33789/35040 | 96 | 100 | 296 | 0 | 741 | 18 |
| SOL | 33915/35040 | 192 | 100 | 296 | 0 | 528 | 9 |

[Quellen und Einzelergebnisse](annual.json)
