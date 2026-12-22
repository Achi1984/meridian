# V12.88–90 · Haltedauer und Abhängigkeit von Einzelgewinnen

Archiv 17409008188, SHA-256 `5dba9b5517ea388bb595a3708ed431cf150dafe72906ee36badc9065f68dcebe`. Früh umfasst 22.10.–02.12.2026 UTC mit 100 Viertelstunden Vorlauf. Spät umfasst 03.–20.12.2026. Die vier Coins wurden bereits anhand dieses Archivs ausgewählt. Beide Zeiträume sind historische Vergleiche ohne unabhängige Bestätigung.

Alle fünf Varianten verwenden dieselben Reversal-Einstiege pro Coin mit 24 Stunden Sperre. Nur vollständige 24-Stunden-Horizonte innerhalb des jeweiligen Fensters zählen. Dadurch entfallen Signale gegenüber den eigenständigen 480-Minuten-Konten. Bei der begleitenden Auswertung der tatsächlichen 480-Minuten-Signale können sich längere Vergleichspositionen überschneiden. Sie dienen nur der Forschung. Die Summen im historischen Vergleich beruhen auf je 1.000 USDT nominal pro Signal und können parallele Positionen enthalten. Sie sind keine Kontorenditen.

Die dynamische Regel prüft alle vier Stunden den Nettogewinn zum letzten Schlusskurs inklusive geschätzter Ausstiegskosten und bis dahin bekannter Fundingraten. Nur bei positivem Netto und einer Trendstärke von mindestens 20 % hält sie weiter. Die Trendstärke ist der Anstieg vom ersten Open bis zum letzten Schlusskurs der vier Stunden geteilt durch die Summe der absoluten Kursänderungen über diesen Pfad aus Open und 16 Schlusskursen. Bei Stillstand oder schwächerem Trend erfolgt der Ausstieg zum nächsten Open, spätestens nach 24 Stunden.

Je Seite 0,07 % einschließlich angenommener Slippage. Funding zu historischen Raten mit dem Kerzenöffnungskurs als Näherung nach Einstieg bis einschließlich Ausstieg. Stress verdoppelt Gebühren und Slippage bei gleichen Ausführungen. Ohne 1 bzw. 3 entfernt je Zeile bis zu ein bzw. drei positive Spitzenergebnisse aus dem jeweiligen Szenario. Bei kleinen Stichproben kann das alle Gewinner entfernen. Beträge in USDT.

[Alle Ergebnisse nach Coin und Fenster](comparison.csv) · n = 0 bezeichnet fehlende Beobachtungen. Die Spalten ex1 und ex3 beziehen sich auf normale Kosten, stress_ex1 und stress_ex3 auf doppelte Handelskosten.

## ENA, LTC, ICP und ETC zusammen

| Fenster | Regel | n | Ø Min. | Netto | Stress | Netto ohne 1 | Netto ohne 3 | Stress ohne 3 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| early | 240 | 42 | 240 | 198.80 | 139.82 | 114.29 | 20.58 | -34.08 |
| early | 480 | 42 | 480 | 104.02 | 45.10 | 20.79 | -110.06 | -164.62 |
| early | 720 | 42 | 720 | 24.42 | -34.44 | -67.39 | -192.05 | -246.55 |
| early | 1440 | 42 | 1440 | -293.13 | -351.77 | -388.47 | -534.00 | -588.26 |
| early | trend | 42 | 360 | 86.82 | 27.92 | 3.59 | -121.05 | -175.60 |
| late | 240 | 30 | 240 | 286.89 | 244.66 | 237.19 | 155.44 | 117.51 |
| late | 480 | 30 | 480 | 689.71 | 647.19 | 520.79 | 376.78 | 338.69 |
| late | 720 | 30 | 720 | 516.68 | 474.29 | 362.29 | 198.83 | 160.87 |
| late | 1440 | 30 | 1440 | 313.23 | 270.98 | 203.19 | 48.82 | 10.96 |
| late | trend | 30 | 392 | 435.24 | 392.90 | 358.81 | 221.21 | 183.22 |

## Alle 46 Märkte

| Fenster | Regel | n | Ø Min. | Netto | Stress | Netto ohne 1 | Netto ohne 3 | Stress ohne 3 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| early | 240 | 597 | 240 | -391.37 | -1227.47 | -493.13 | -674.99 | -1506.69 |
| early | 480 | 597 | 480 | -567.61 | -1403.59 | -757.38 | -1016.30 | -1847.76 |
| early | 720 | 597 | 720 | 404.25 | -432.40 | 267.00 | 4.08 | -828.10 |
| early | 1440 | 597 | 1440 | -3284.12 | -4118.20 | -3443.05 | -3748.71 | -4578.25 |
| early | trend | 597 | 331 | -708.49 | -1544.37 | -843.15 | -1086.83 | -1918.24 |
| late | 240 | 326 | 240 | 643.96 | 186.79 | 502.26 | 253.49 | -199.20 |
| late | 480 | 326 | 480 | 2093.59 | 1635.41 | 1865.12 | 1574.75 | 1121.14 |
| late | 720 | 326 | 720 | 537.36 | 80.27 | 259.95 | -30.40 | -482.88 |
| late | 1440 | 326 | 1440 | 435.76 | -21.25 | 234.39 | -124.91 | -577.32 |
| late | trend | 326 | 339 | 967.68 | 510.29 | 748.69 | 510.04 | 57.17 |

## ENA

| Fenster | Regel | n | Ø Min. | Netto | Stress | Netto ohne 1 | Netto ohne 3 | Stress ohne 3 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| early | 240 | 20 | 240 | 34.98 | 6.93 | -13.52 | -102.58 | -126.32 |
| early | 480 | 20 | 480 | -38.45 | -66.45 | -108.34 | -222.76 | -246.42 |
| early | 720 | 20 | 720 | -38.85 | -66.84 | -130.67 | -253.56 | -277.20 |
| early | 1440 | 20 | 1440 | -31.96 | -59.96 | -127.31 | -249.81 | -273.45 |
| early | trend | 20 | 372 | -95.46 | -123.42 | -164.54 | -269.67 | -293.30 |
| late | 240 | 9 | 240 | 153.31 | 140.59 | 110.03 | 39.80 | 31.36 |
| late | 480 | 9 | 480 | 448.08 | 435.16 | 279.17 | 135.16 | 126.66 |
| late | 720 | 9 | 720 | 402.74 | 389.85 | 248.35 | 94.28 | 85.81 |
| late | 1440 | 9 | 1440 | 280.20 | 267.40 | 170.17 | 15.80 | 7.38 |
| late | trend | 9 | 533 | 279.85 | 267.04 | 203.42 | 65.82 | 57.37 |

## LTC

| Fenster | Regel | n | Ø Min. | Netto | Stress | Netto ohne 1 | Netto ohne 3 | Stress ohne 3 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| early | 240 | 6 | 240 | -1.75 | -10.16 | -28.87 | -45.49 | -49.66 |
| early | 480 | 6 | 480 | 0.69 | -7.72 | -43.34 | -77.17 | -82.72 |
| early | 720 | 6 | 720 | 33.39 | 24.96 | -20.55 | -56.56 | -60.72 |
| early | 1440 | 6 | 1440 | -76.12 | -84.48 | -123.12 | -138.82 | -142.92 |
| early | trend | 6 | 360 | 9.05 | 0.64 | -44.89 | -50.86 | -56.43 |
| late | 240 | 10 | 240 | 75.62 | 61.56 | 25.92 | -24.05 | -33.84 |
| late | 480 | 10 | 480 | 156.38 | 142.26 | 107.01 | 39.33 | 29.49 |
| late | 720 | 10 | 720 | 110.32 | 96.24 | 70.72 | -5.01 | -14.81 |
| late | 1440 | 10 | 1440 | 25.25 | 11.22 | -25.68 | -101.33 | -111.06 |
| late | trend | 10 | 384 | 103.38 | 89.29 | 43.63 | -24.05 | -33.84 |

## ICP

| Fenster | Regel | n | Ø Min. | Netto | Stress | Netto ohne 1 | Netto ohne 3 | Stress ohne 3 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| early | 240 | 10 | 240 | 142.96 | 128.85 | 58.45 | -22.61 | -32.40 |
| early | 480 | 10 | 480 | 93.88 | 79.80 | 10.65 | -86.90 | -96.64 |
| early | 720 | 10 | 720 | -9.73 | -23.73 | -61.62 | -146.21 | -155.92 |
| early | 1440 | 10 | 1440 | -142.53 | -156.44 | -214.81 | -282.11 | -293.12 |
| early | trend | 10 | 360 | 134.30 | 120.20 | 51.07 | -29.70 | -39.49 |
| late | 240 | 5 | 240 | 38.21 | 31.18 | 26.04 | 8.43 | 5.62 |
| late | 480 | 5 | 480 | 41.49 | 34.46 | 15.87 | 2.17 | -0.63 |
| late | 720 | 5 | 720 | -15.37 | -22.36 | -47.26 | -51.63 | -55.80 |
| late | 1440 | 5 | 1440 | 34.58 | 27.55 | -19.01 | -75.42 | -78.17 |
| late | trend | 5 | 288 | 31.37 | 24.35 | 20.93 | 8.43 | 5.62 |

## ETC

| Fenster | Regel | n | Ø Min. | Netto | Stress | Netto ohne 1 | Netto ohne 3 | Stress ohne 3 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| early | 240 | 6 | 240 | 22.62 | 14.20 | 2.20 | -10.12 | -14.31 |
| early | 480 | 6 | 480 | 47.90 | 39.46 | 8.55 | -3.52 | -7.72 |
| early | 720 | 6 | 720 | 39.62 | 31.18 | 2.89 | -43.27 | -47.44 |
| early | 1440 | 6 | 1440 | -42.52 | -50.89 | -78.12 | -94.44 | -98.86 |
| early | trend | 6 | 320 | 38.93 | 30.49 | 2.20 | -10.12 | -14.31 |
| late | 240 | 6 | 240 | 19.76 | 11.34 | -5.10 | -31.88 | -36.06 |
| late | 480 | 6 | 480 | 43.75 | 35.32 | 18.02 | -26.42 | -30.60 |
| late | 720 | 6 | 720 | 18.99 | 10.57 | -64.38 | -84.05 | -89.60 |
| late | 1440 | 6 | 1440 | -26.81 | -35.19 | -65.96 | -91.16 | -96.70 |
| late | trend | 6 | 280 | 20.64 | 12.22 | -5.10 | -31.88 | -36.06 |

## Reproduktion

```sh
export PYTHONPATH=scripts/lab90:scripts/reversal240:scripts:scripts/v12
python3 -m unittest discover -s scripts/lab90
python3 scripts/lab90/research90.py final.zip
```
