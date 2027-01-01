# QT206–210 · Was bleibt ohne die stärkste Phase?

[Festlegung #3533](https://github.com/Achi1984/meridian/issues/3533). Alle Prüfungen verwenden bereits bekannte Modellverläufe. Das Weglassen besonders guter Zeitabschnitte zeigt, wie stark diese das jeweilige Ergebnis tragen. Die ursprünglichen Handelsregeln bleiben unverändert.

## QT206 und QT207 · RE134 gegen RE81

[Kalenderjahre](history_calendar.csv) und [Vergleich](history_years.csv). Beide Modelle zielen auf 5 % jährliche Volatilität. In jedem vollständigen Kalenderjahr wird das Startvermögen neu auf 1.000 USD gesetzt. Die Jahresdifferenz ist der Endwert von RE134 abzüglich RE81. Die Szenarien teilen dieselben Marktdaten. Der Vergleich nutzt nur Januarstarts, damit sich die Zeiträume innerhalb eines Szenarios nicht überlappen.

| Eine Sitzung Verzögerung | RE134 vorn | Mittlere Differenz | Ohne Jahr des größten Vorsprungs |
|---|---:|---:|---:|
| 2016–2019 Basis | 2/4 | +30,04 USD | +6,64 USD |
| 2016–2019 Stress | 2/4 | +26,31 USD | +1,54 USD |
| 2021–2025 Basis | 3/5 | −0,05 USD | −7,80 USD |
| 2021–2025 Stress | 1/5 | −4,46 USD | −12,29 USD |

Die größten Vorsprünge entstanden 2017 bzw. 2024. Die drei jüngeren Jahressiege reichen im Mittel knapp nicht aus, um die zwei Rückstände auszugleichen. Die getrennten Reihen bieten für 2020 und 2026 kein vollständiges Kalenderjahr. Auch bei zwei Sitzungen Verzögerung ist der jüngere mittlere Vorsprung nach Weglassen von 2024 negativ.

## QT208 und QT209 · Momentum

[Ergebnisse](history_momentum.csv) für 53 Wochen ab 2. Januar 2024. Das stärkste Monatsergebnis wird nach dem Monat des Wocheneinstiegs gruppiert. Für jede Auslassung wird die Rendite der betroffenen Zeitabschnitte auf null gesetzt. Der übrige Verlauf wird mit Wiederanlage berechnet.

| Modell, jeweils ab 1.000 USD | Endwert | Ohne besten Monat | Ohne beste Woche | Ohne fünf beste Wochen |
|---|---:|---:|---:|---:|
| Residual Momentum | 1.637,80 | 1.205,23 | 1.220,41 | 630,96 |
| Residual unter Stress | 1.321,55 | 1.000,86 | 995,73 | 525,95 |
| Rohes Momentum | 1.183,31 | 710,49 | 929,91 | 478,94 |
| Rohes Momentum unter Stress | 938,65 | 573,65 | 746,36 | 388,62 |

Der stärkste Monat von Residual Momentum war März. Unter Stress bleibt ohne diesen Monat ein Plus von 0,86 USD, während bereits das Weglassen der besten Einzelwoche einen Verlust ergibt. Das rohe Momentum hatte seinen stärksten Monat im September. Der maximale Rückgang im Basisfall lag bei 47,96 % für Residual und 65,64 % für das rohe Modell. Eine einzelne Beobachtungsperiode rechtfertigt keine Einsatzfreigabe.

## QT210 · ALGO 120 mit BTC-Filter

[Einzelperioden](history_algo.csv) und [Zusammenfassung](history_filter.csv). Bei einer Minute Verzögerung und 7 Basispunkten je Seite war nur Januar bis November 2026 positiv. Über die fünf entsprechenden Abschnitte 2022–2026 lag der Median bei −16,31 %. Nach Weglassen des jeweils besten Monats waren alle fünf negativ. Dasselbe gilt unter doppelten Kosten. Gegenüber dem ungefilterten Modell mit gleicher mittlerer Quote lag die BTC-Freigabe in beiden Kostenfällen jeweils zweimal vorn. Die nachträglich ermittelte Vergleichsquote ist vorab unbekannt. Die Kelly-Rechnung setzte im Basisfall in drei der fünf Zeiträume vollständig aus.

## Reproduktion

Die Kalenderdatei enthält ausschließlich die Zeilen mit calendar=1 aus [früher Reihe](https://github.com/Achi1984/meridian/blob/30abe53133e63e56bb6deb5e15d66249464e9f17/research/qt141-160/risk_early.csv) und [später Reihe](https://github.com/Achi1984/meridian/blob/30abe53133e63e56bb6deb5e15d66249464e9f17/research/qt141-160/risk_late.csv) in dieser Reihenfolge. Die [BTC31–40-Ergebnisse](https://github.com/Achi1984/meridian/blob/119b4cca44d6a6a5147defa17bdb898ffd7ac144/research/btc31-40/years.csv) sind unverändert kopiert. Die [Wochen](../qt81-100/weekly.csv) werden gegen [QT86–90](../qt81-100/momentum.csv) abgeglichen. In research/qt201-220 mit Python, pandas und NumPy zuerst `python -m unittest test_history`, danach `python history.py` ausführen. Vier Prüfsummen sichern den Eingang. Alle Zeiträume und Kostenannahmen bleiben getrennt.
