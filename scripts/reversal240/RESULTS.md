# V12.69–71 · Gewinnsicherung im direkten Vergleich

Archiv 17409008188, 22. Oktober bis 20. Dezember 2026. 46 Märkte mit geprüften Daten. 100 Kerzen Vorlauf, ab 3. Dezember zweites Fenster ohne Übernahme offener Trades. Bereits für die Strategieauswahl verwendete Daten. Kein unabhängiger Nachweis.

Ausgangspunkt sind die Zwischengewinne früherer Verlusttrades. Nur abgeschlossene Viertelstunden zählen. Nach mindestens 0,5 % Netto am Schluss aktiviert sich die Sicherung. protect reagiert auf die Rückgabe von mindestens der Hälfte des höchsten Netto-Schlussgewinns, momentum auf zwei aufeinanderfolgende tiefere Schlusskurse nach Aktivierung. both nimmt den ersten Auslöser. Abrechnung jeweils zum nächsten Open, spätestens wie fixed zum Zeitlimit. Kurslücken können Gewinne aufzehren.

1.000 USDT nominal je Trade, 7 Basispunkte je Seite inklusive Schlupf und tatsächliches Funding nach Einstieg bis einschließlich Ausstieg. Stress verdoppelt die Handelskosten für dieselben Ausführungen. Ohne Tag entfernt im Stress den besten UTC-Einstiegstag. Jede Ausstiegsregel erhält identische Einstiege je Coin und Haltedauer. Kein Wiedereinstieg vor dem festen Zeitlimit. Offene Vergleichspaare sind vollständig ausgeschlossen. Die Summen über Märkte erlauben parallele Positionen und sind keine Kontorenditen.

Gerettet zählt Verluste der festen Regel mit alternativem Netto ab null. Gekürzt zählt alle schlechter gestellten Gewinner, einschließlich der ins Minus gedrehten. Δ Verlust und Δ Rest zeigen den Nettounterschied gegenüber der festen Variante getrennt nach ursprünglich negativen und übrigen Trades.

[Alle Ergebnisse nach Coin und Fenster](variants.csv) · n1/n2 sind abgeschlossene Trades, pending zählt ausgeschlossene Paare, flipped zählt ins Minus gedrehte Gewinner, funding ist bei positivem Vorzeichen eine Belastung.

## ALGO

| Min. | Regel | Anzahl | Offen | Netto | Stress | Ohne Tag | Gerettet | Gekürzt | Δ Verlust | Δ Rest |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 120 | fixed | 45 | 0 | 414.07 | 350.73 | 261.94 | 0 | 0 | 0.00 | 0.00 |
| 120 | protect | 45 | 0 | 264.93 | 201.71 | 107.21 | 5 | 9 | 77.83 | -226.96 |
| 120 | momentum | 45 | 0 | 422.44 | 359.10 | 240.48 | 1 | 4 | 52.23 | -43.86 |
| 120 | both | 45 | 0 | 296.94 | 233.69 | 117.12 | 5 | 10 | 84.45 | -201.58 |
| 180 | fixed | 41 | 0 | 625.02 | 567.15 | 376.22 | 0 | 0 | 0.00 | 0.00 |
| 180 | protect | 41 | 0 | 338.84 | 281.17 | 133.42 | 2 | 14 | 63.33 | -349.51 |
| 180 | momentum | 41 | 0 | 569.82 | 511.98 | 312.65 | 1 | 10 | 53.87 | -109.07 |
| 180 | both | 41 | 0 | 368.50 | 310.80 | 156.43 | 2 | 16 | 63.33 | -319.86 |
| 240 | fixed | 37 | 0 | 637.79 | 585.51 | 373.12 | 0 | 0 | 0.00 | 0.00 |
| 240 | protect | 37 | 0 | 369.19 | 317.10 | 234.62 | 2 | 12 | 145.55 | -414.15 |
| 240 | momentum | 37 | 0 | 468.22 | 416.06 | 292.54 | 0 | 13 | 49.29 | -218.86 |
| 240 | both | 37 | 0 | 345.22 | 293.14 | 169.62 | 2 | 17 | 145.55 | -438.13 |

## ICP

| Min. | Regel | Anzahl | Offen | Netto | Stress | Ohne Tag | Gerettet | Gekürzt | Δ Verlust | Δ Rest |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 120 | fixed | 18 | 0 | 155.23 | 129.91 | 75.44 | 0 | 0 | 0.00 | 0.00 |
| 120 | protect | 18 | 0 | 134.86 | 109.55 | 55.08 | 2 | 4 | 13.25 | -33.62 |
| 120 | momentum | 18 | 0 | 113.44 | 88.15 | 51.67 | 1 | 4 | -1.08 | -40.71 |
| 120 | both | 18 | 0 | 107.72 | 82.43 | 49.83 | 2 | 6 | 13.25 | -60.77 |
| 180 | fixed | 16 | 0 | 154.30 | 131.77 | 66.31 | 0 | 0 | 0.00 | 0.00 |
| 180 | protect | 16 | 0 | 159.17 | 136.65 | 70.78 | 2 | 4 | 12.01 | -7.14 |
| 180 | momentum | 16 | 0 | 109.94 | 87.45 | 50.32 | 0 | 5 | -9.62 | -34.74 |
| 180 | both | 16 | 0 | 134.91 | 112.40 | 75.28 | 2 | 5 | 12.01 | -31.39 |
| 240 | fixed | 15 | 0 | 181.16 | 160.02 | 76.97 | 0 | 0 | 0.00 | 0.00 |
| 240 | protect | 15 | 0 | 175.82 | 154.68 | 71.63 | 3 | 5 | 17.90 | -23.25 |
| 240 | momentum | 15 | 0 | 122.42 | 101.32 | 57.54 | 1 | 5 | 0.98 | -59.72 |
| 240 | both | 15 | 0 | 139.94 | 118.83 | 75.04 | 3 | 6 | 17.90 | -59.13 |

## Alle 46 Coins

| Min. | Regel | Anzahl | Offen | Netto | Stress | Ohne Tag | Gerettet | Gekürzt | Δ Verlust | Δ Rest |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 120 | fixed | 1766 | 1 | -1430.91 | -3904.03 | -5297.44 | 0 | 0 | 0.00 | 0.00 |
| 120 | protect | 1766 | 1 | -2646.06 | -5118.34 | -6196.47 | 97 | 215 | 1682.97 | -2898.12 |
| 120 | momentum | 1766 | 1 | -2559.55 | -5031.89 | -6321.04 | 52 | 178 | 1004.06 | -2132.71 |
| 120 | both | 1766 | 1 | -3016.12 | -5488.14 | -6442.90 | 99 | 270 | 1737.45 | -3322.67 |
| 180 | fixed | 1627 | 3 | -2079.21 | -4357.13 | -5715.85 | 0 | 0 | 0.00 | 0.00 |
| 180 | protect | 1627 | 3 | -3223.29 | -5500.42 | -6603.68 | 129 | 283 | 2945.84 | -4089.92 |
| 180 | momentum | 1627 | 3 | -2875.98 | -5153.35 | -6722.02 | 83 | 297 | 2262.31 | -3059.08 |
| 180 | both | 1627 | 3 | -3271.54 | -5548.64 | -6725.62 | 133 | 353 | 3117.52 | -4309.86 |
| 240 | fixed | 1547 | 3 | -871.97 | -3038.66 | -4298.93 | 0 | 0 | 0.00 | 0.00 |
| 240 | protect | 1547 | 3 | -2960.33 | -5125.56 | -5977.30 | 145 | 357 | 3654.55 | -5742.90 |
| 240 | momentum | 1547 | 3 | -2513.90 | -4679.45 | -6170.21 | 108 | 366 | 3012.90 | -4654.82 |
| 240 | both | 1547 | 3 | -2840.04 | -5005.37 | -6172.30 | 150 | 419 | 3914.13 | -5882.21 |

## Fester Ausstieg nach 240 Minuten

Alle Märkte mit positivem Stress in beiden Zeitfenstern und positivem Gesamtstress ohne besten Tag. Die Auswahl ist rückblickend und berücksichtigt keine Korrektur für Mehrfachtests.

| Coin | Früh n | Spät n | Netto | Stress früh | Stress spät | Ohne Tag |
|---|---:|---:|---:|---:|---:|---:|
| ALGO | 14 | 23 | 637.79 | 150.08 | 435.43 | 373.12 |
| ENA | 43 | 19 | 258.76 | 37.82 | 133.90 | 93.47 |
| ETC | 9 | 10 | 121.64 | 4.72 | 90.22 | 40.96 |
| ICP | 10 | 5 | 181.16 | 128.85 | 31.18 | 76.97 |
| LTC | 8 | 12 | 105.41 | 10.02 | 67.30 | 41.99 |
