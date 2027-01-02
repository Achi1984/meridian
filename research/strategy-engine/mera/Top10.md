# Meridian Scout · Top 10 der Forschung

Stand 02.01.2027 · [Prüfplan #3963](https://github.com/Achi1984/meridian/issues/3963). Vier Einzelstrategien und alle sechs gleichgewichteten Paare. Je 21 Wochen pro Jahr mit 1.000 USDT Neustart. Keine Handelsfreigabe.

Stressnetto in USDT bei erhöhten Kosten. Δ ist der Ranggewinn gegenüber 2024–25. DD ist der größte jährliche Rückgang auf Wochenbasis im Stress. Ohne Top 3 zeigt das schwächste Stressjahr nach Abzug der drei besten Wochen je Jahr.

| Rang | Korb | Δ | 2024 | 2025 | 2026 | DD % | Ohne Top 3 | Ausschlussgrund |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | ALGO+RE134 | +4 | +19,68 | +39,12 | -6,24 | 1,68 | -25,65 | Stress ≤ 0 in 2026 |
| 2 | ALGO | +5 | +1,46 | -13,49 | +2,99 | 3,23 | -40,41 | Stress ≤ 0 in 2025 |
| 3 | RE134 | +1 | +38,18 | +94,06 | -15,48 | 3,49 | -41,97 | Stress ≤ 0 in 2026 |
| 4 | TTF135+ALGO | -1 | +115,96 | +68,12 | -73,17 | 7,87 | -129,04 | Stress ≤ 0 in 2026 |
| 5 | TTF135+RE134 | -3 | +136,45 | +124,26 | -81,85 | 9,01 | -140,02 | Stress ≤ 0 in 2026 |
| 6 | TTF135+WLD | +0 | +79,73 | +19,47 | -106,14 | 10,61 | -150,23 | Stress ≤ 0 in 2026 |
| 7 | TTF135 | -6 | +222,43 | +149,32 | -146,98 | 15,03 | -249,40 | Stress ≤ 0 in 2026 |
| 8 | WLD+RE134 | +0 | -14,97 | -8,10 | -41,53 | 4,15 | -58,12 | Stress ≤ 0 in 2024, 2025, 2026 |
| 9 | ALGO+WLD | +0 | -32,60 | -58,29 | -32,68 | 5,83 | -75,35 | Stress ≤ 0 in 2024, 2025, 2026 |
| 10 | WLD | +0 | -65,83 | -101,33 | -67,29 | 10,13 | -122,60 | Stress ≤ 0 in 2024, 2025, 2026 |

ALGO bezeichnet ALGO 120. Δ ist ein historischer Vergleich, keine Änderung seit dem letzten Bericht. Die Rangfolge berücksichtigt zuerst die Anzahl positiver Stressjahre, dann das schlechteste Stressjahr und zuletzt die Korb-ID.

## Dynamische Gewichtung gegenüber Gleichgewichtung

- Basis · 24/30 mit kleinerem Drawdown, davon 5 auch mit höherem Netto.
- Stress · 24/30 mit kleinerem Drawdown, davon 15 auch mit höherem Netto.

Dynamisch im Mittel 45,9 % investiert gegenüber 100 % fest. Das geringere Risiko kann durch die höhere Cashquote entstehen.

## Marktphasen vor Wochenbeginn

Mittlerer wöchentlicher Stressbeitrag in USDT. BTC relativ zum 200-Tage-Schnitt, Plus bei steigendem Schnitt über 28 Tage, sonst Minus. Leere Gruppen bleiben unbewertet.

| Korb | oben+ (35) | oben- (6) | unten+ (12) | unten- (10) |
|---|---:|---:|---:|---:|
| ALGO+RE134 | +0,99 | -0,75 | +1,19 | +0,83 |
| ALGO | +0,37 | -1,43 | -0,30 | -0,98 |
| RE134 | +1,65 | -0,05 | +2,74 | +2,66 |
| TTF135+ALGO | +4,10 | -4,40 | +0,15 | -0,78 |
| TTF135+RE134 | +4,90 | -3,78 | +1,67 | +0,99 |
| TTF135+WLD | +2,07 | -5,76 | -2,15 | -1,90 |
| TTF135 | +7,74 | -7,91 | +0,56 | -0,56 |
| WLD+RE134 | -0,99 | -2,33 | -1,13 | -0,25 |
| ALGO+WLD | -1,56 | -2,98 | -2,55 | -2,06 |
| WLD | -3,42 | -4,54 | -4,71 | -3,10 |

## Grenzen

63 gemeinsame Wochen. Die Körbe überschneiden sich. 32 Wochenstarts mit Altbestand im Ausgangspanel. Die Simulation lässt Umbuchungen zu, deren Ausführbarkeit offen ist. Kein unabhängiger Nachweis. Der kleinste beobachtete korrigierte p-Wert beträgt 0,9375. Selbst im besten Fall wären mit sieben Blöcken nur 60/128 ≈ 0,469 erreichbar.

Außerhalb der Rangliste bleiben PF173 (anderer Zeitraum und Kapitaleinsatz), QT/BTC (abweichende Ereignisstichprobe), WT (überlappende Fenster und Datenlücken), QF (keine vollständige Vorwärtswoche zum Stichtag) und NS01 (gesperrte Gesamtwertung).

[Methodik und Datenquellen](README.md) · [ME](ME.csv) · [RA](RA.csv) · [EV](EV.csv)
