# Meridian · Morgenbericht V12.170

Auswertung 2026-12-27 UTC · Test 2026-12-02 bis 2026-12-26 exklusiv. Vergleich ab 2026-11-08. Je 24 Tage und 1.000 USDT, keine Übernahme von Gewinnen.

Weitere Prüfung · keine Variante qualifiziert. Kein automatischer Start.

| Hypothese | Vorher | Signale | Trades | Brutto | Kosten | Funding | Netto | Stress | Ohne 3 | DD % | p Holm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Gegenbewegung | +1.75 | 199 | 132 | +22.02 | 17.61 | +0.05 | +4.45 | -13.16 | -13.34 | 2.21 | 1.0000 |
| Funding | +3.19 | 18 | 18 | +0.51 | 2.40 | +0.00 | -1.88 | -4.28 | -10.15 | 0.60 | 1.0000 |
| Preisdifferenz | +0.00 | 1 | 1 | -3.75 | 0.40 | +0.00 | -4.14 | -4.54 | -4.14 | 1.50 | 1.0000 |
| Relative Stärke | -4.82 | 54 | 44 | +1.68 | 8.81 | +0.05 | -7.09 | -15.90 | -22.73 | 2.10 | 1.0000 |
| Volumenausbruch | -43.06 | 342 | 191 | +3.25 | 25.46 | +0.06 | -22.16 | -47.62 | -42.55 | 5.07 | 1.0000 |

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

[Daten und Prüfsummen](report.json) · [Simulierte Trades](journal.csv) · [GitHub-Lauf](https://github.com/Achi1984/meridian/actions/runs/52045744727)
