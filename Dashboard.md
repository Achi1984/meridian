# Meridian · Morgenbericht V12.170

Auswertung 2027-01-01 UTC · Test 2026-12-07 bis 2026-12-31 exklusiv. Vergleich ab 2026-11-13. Je 24 Tage und 1.000 USDT, keine Übernahme von Gewinnen.

Weitere Prüfung · keine Variante qualifiziert. Kein automatischer Start.

| Hypothese | Vorher | Signale | Trades | Brutto | Kosten | Funding | Netto | Stress | Ohne 3 | DD % | p Holm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gegenbewegung | -14.68 | 128 | 94 | +26.26 | 12.55 | +0.05 | +13.76 | +1.21 | +3.97 | 2.11 | 1.0000 |
| Funding | +2.15 | 18 | 18 | +2.91 | 2.40 | +0.00 | +0.52 | -1.88 | -5.75 | 0.51 | 1.0000 |
| Preisdifferenz | -4.14 | 0 | 0 | +0.00 | 0.00 | +0.00 | +0.00 | +0.00 | +0.00 | 0.00 | 1.0000 |
| Relative Stärke | +9.82 | 32 | 27 | -2.63 | 5.40 | +0.01 | -8.02 | -13.42 | -17.89 | 1.56 | 1.0000 |
| Volumenausbruch | -21.14 | 343 | 198 | -20.09 | 26.43 | +0.02 | -46.51 | -72.94 | -55.31 | 5.13 | 1.0000 |

## Fünf feste Regeln

- **Funding** (BTC, ETH, SOL) · 15 Minuten nach Funding gegen das Vorzeichen ab 1 bp und dem 90. Perzentil der Beträge der vorherigen 7 Tage.
- **Gegenbewegung** (BTC, ETH, SOL) · Gegenbewegung nach mindestens 1,5 % in einer Stunde, doppeltem Volumen der letzten Schockkerze gegenüber dem 24-h-Median und einer Umkehrkerze (Liquidationsindikator ohne Liquidationsdaten).
- **Volumenausbruch** (BTC, ETH, SOL) · Dem Schlussausbruch aus der vorigen 6-Stunden-Spanne bei mindestens doppeltem Volumen gegenüber dem 24-h-Median folgen.
- **Relative Stärke** (ETH, SOL) · ETH oder SOL beim Überschreiten von ±1,5 Prozentpunkten gegenüber BTC in 4 Stunden in Richtung der eigenen gleichgerichteten Bewegung handeln.
- **Preisdifferenz** (BTC) · BTC auf OKX gegen die erste Abweichung des OKX/Binance-Preisverhältnisses um mindestens 5 bp vom rollierenden Median der vorigen 24 Stunden handeln (einseitig).

OKX USDT-Swaps, gleiche Startanteile pro Markt. Einstieg nächste 15-Minuten-Eröffnung, 25 % des jeweiligen Startanteils, höchstens verfügbares Kapital. Stopp 1,5 % mit Kurslücken, Ende nach vier Stunden oder am Fensterende. Ein Trade je Markt gleichzeitig. Je Seite 5 bp Gebühren und 3 bp Slippage als Modell, Funding mit historischen Sätzen zum Eröffnungskurs. Stress verdoppelt Gebühren und Slippage. Ohne 3 entfernt bis zu drei größte Nettogewinner bei gleichen Mengen.

Acht Dreitagesblöcke einschließlich Pausen. Einseitiger Vorzeichentest auf positive Blöcke unter angenommener Unabhängigkeit, Holm für fünf Regeln. Zusätzlich positiver Vorzeitraum, mindestens 30 Testtrades, positiver Stress und positiv ohne drei Gewinner. Nächtliche Fenster überlappen. Keine Korrektur über die Nächte. Historische Forschung, kein unabhängiger Vorwärtstest.

## Isolierte Störungstests

7/7 bestanden · Blitzcrash, Doppelauftrag nach Neustart, Veralteter Kurs, Falsche Zeitzone, Stopp verpasst, API-Zeitüberschreitung, Teilausführung

[Daten und Prüfsummen](report.json) · [Simulierte Trades](journal.csv) · [GitHub-Lauf](https://github.com/Achi1984/meridian/actions/runs/53077271714)
