# M19.127 · Marktphasen für BTC und ETH

**Ergebnis.** Im Jahr 2026 bis zum 20. Dezember entfielen 31,4 % der Tage auf die Bärenphase. Das ist mehr als doppelt so viel wie 2025. Die Rendite der Folgewoche war in dieser Phase 2026 deutlich negativ, 2024 und 2025 jedoch positiv. Daraus lässt sich keine über die Jahre stabile Short-Regel ableiten.

| UTC-Jahr | Beobachtete Tage | Bär | Seitwärts | Bulle | Phasenwechsel | Wechsel der 7-Tage-Richtung |
|---|---:|---:|---:|---:|---:|---:|
| 2024 ab 29.01. | 338 | 26 | 224 | 88 | 32 | 48 |
| 2025 | 365 | 49 | 253 | 63 | 26 | 71 |
| 2026 bis 20.12. | 354 | 111 | 195 | 48 | 28 | 66 |

## Mittlere Rendite der folgenden sieben Tage

Die Klammer enthält die Zahl der Montage. Die fünf Spalten zeigen zwei getrennte Auswertungen derselben Wochen. Die ersten drei gruppieren nach Marktphase und die letzten zwei nach der bisherigen Siebentagesrichtung.

| Jahr | Bär | Seitwärts | Bulle | Vorwoche ≤ 0 | Vorwoche > 0 |
|---|---:|---:|---:|---:|---:|
| 2024 | +5,73 % (3) | +0,78 % (33) | +2,67 % (12) | −0,24 % (22) | +3,09 % (26) |
| 2025 | +0,01 % (7) | −0,72 % (35) | +2,46 % (9) | −0,73 % (23) | +0,49 % (28) |
| 2026 | −4,18 % (17) | +0,82 % (26) | −0,88 % (7) | −1,65 % (29) | −0,38 % (21) |

2026 waren vier der 17 Folgewochen nach Montagen in der Bärenphase positiv. Von den sieben Wochen nach Montagen in der Bullenphase waren es zwei. Die kleinen Stichproben und die zeitliche Häufung einzelner Marktphasen begrenzen die Aussagekraft.

## Berechnung und Abgrenzung

- Binance-Perpetuals BTC und ETH aus dem lokalen 15-Minuten-Archiv m193. Jede Tageslogrendite verwendet den ersten Open und letzten Close desselben UTC-Tages. Für Tag t gehen nur die 28 abgeschlossenen Tage vor t in die Einstufung ein. Die 1.057 Beobachtungen laufen vom 29.01.2024 bis einschließlich 20.12.2026. Ab 2027 Wiener Zeit gilt die Sperre.
- Der Tageswert r ist der arithmetische Mittelwert beider Logrenditen. Die Summe der 28 Tageswerte wird durch die Wurzel der Summe ihrer Quadrate geteilt. Bei Nenner null gilt z = 0. Die vorab festgelegten Grenzen sind z ≤ −1 für Bär, z ≥ 1 für Bulle und dazwischen Seitwärts. Die getrennte Richtungsdiagnose vergleicht die Summe der letzten sieben Tageswerte mit null.
- Wechsel zählen nur innerhalb desselben Kalenderjahrs. Die Spalten to_* in [phase130.csv](phase130.csv) zählen auch das Verbleiben in derselben Phase. changes_out zählt nur tatsächliche Wechsel aus dem jeweiligen Zustand.
- Für die Folgerendite gelten volle Wochen Montag bis Sonntag im selben Kalenderjahr. Dadurch überschneiden sich die 149 Messfenster nicht. Je Woche wird exp(Summe der sieben Tageswerte) − 1 berechnet, anschließend das arithmetische Mittel je Gruppe. Das beschreibt die geometrische Preisentwicklung beider Märkte ohne Gebühren oder Funding. Für die Handelsentscheidung wird die Folgewoche nie verwendet.

    python phase130.py /tmp > phase130.csv
    python -m unittest test_phase130
