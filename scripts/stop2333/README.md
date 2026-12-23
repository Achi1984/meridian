# Tag 60 Short · Wie viel kostet der Schutz vor Kurssprüngen?

[Regeln vor dem Test](https://github.com/Achi1984/meridian/issues/2333) · [Datenbasis](https://github.com/Achi1984/meridian/pull/2332) · [Minutendaten](https://github.com/Achi1984/meridian/actions/runs/51431353942) · [Gegenprüfung](https://github.com/Achi1984/meridian/issues/2334)

**Keine Variante erfüllt die Kriterien in beiden Zeitblöcken.** 549 gemeinsame Einstiege, 120 Stunden ab 00 UTC, 100 USDT nominal je Trade, kein Nachbesetzen. Alle Summen in USDT nach Funding und 10 Basispunkten je Seite. Stress verdoppelt die Ausführungskosten und entfernt anschließend die fünf besten Einstiegswochen der jeweiligen Variante. Modellrechnung ohne Margin, Zinseszins oder Liquidation. Bei gleichzeitig offenen Trades addiert sich der Kapitalbedarf. Verluste über 100 USDT sind keine durchfinanzierte Kontosimulation.

| Auswahl | n | Halten | Stopp | Stress Halten | Stress Stopp |
|---|---:|---:|---:|---:|---:|
| Alle | 549 | 661,95 | 166,06 | −33,75 | −433,37 |
| Umsatz ≥ 10 Mio. | 358 | 423,43 | 289,56 | −169,09 | −156,96 |
| Tiefe ≥ 50.000 | 338 | 616,18 | 187,05 | 72,31 | −258,69 |
| Beide | 272 | 488,41 | 113,21 | 4,85 | −239,37 |

## Was der Stopp verändert

235 Auslösungen. 80 Verbesserungen um zusammen 1.322,16, 155 Verschlechterungen um 1.818,05. 67 spätere Gewinner enden negativ. BTWUSDT am 03.08.2026 verbessert sich von −175,43 auf −10,17, TRADOORUSDT am 18.11.2025 fällt von +67,48 auf −9,49. Schlechtester Stopp VOXELUSDT −16,05. Beim zusätzlichen Stress zum Minutenhoch bleiben über alle Trades 75,05, bei doppelten Kosten −34,60.

Gepaarter Unterschied Stopp gegenüber Halten −495,89. 95%-Intervall des mittleren Unterschieds je Kalenderwoche [−5,02 bis +1,40]. Die Stichprobe zeigt keinen statistisch gesicherten Vorteil oder Nachteil. Zirkuläre Vierwochenblöcke, 10.000 Ziehungen, Seed 2333, leere Einstiegswochen null. Kalender 29.11.2021 bis 30.11.2026, Trennung Januar 2024. Bereits bekannte, selektierte Fälle, kein unabhängiger Nachweis. 2027 gesperrt.

Bei fallendem BTC (30 Tage unter −5 %) kostet der Stopp 475,81, bei steigendem 185,10. Seitwärts verbessert er das Ergebnis um 166,02 auf −9,61. Bei hilfreichen gegenüber schädlichen Stopps lag die mediane OI-Änderung am Vortag bei −1,30 gegenüber −0,66 %, der letzte Funding-Satz jeweils bei +0,5 bp. Nur Diagnose, keine neuen Filter.

## Was der Tiefenfilter aussagt

Ohne Stopp wirkt die Tiefe im Gesamtstress günstig. Bis Ende 2023 bleiben im Stress −141,28, ab 2024 +102,24. 27 der 99 frühen Fälle haben keine Tiefendaten und lieferten beim Halten insgesamt +156,89. Später fehlt nur einer. Damit hängt das Ergebnis auch von der Datenverfügbarkeit ab. Ohne Filter und ohne Stopp sind die jeweiligen Stresswerte −99,47 und −160,74. Keine Erhöhung des Risikos ableitbar.

## Reproduktion

- Python 3.11+, numpy 2.3.5 und pandas 2.2.3. Im Ordner python -m unittest test_stop und python replay.py. Die zwei cases-Dateien genügen. results.csv enthält drei Ausführungen je Auswahl und Block. vs_base, lo und hi vergleichen jeweils mit ungefiltertem Halten. diagnostics.csv zeigt die Stoppwirkung innerhalb der Gruppen.
- 550 Fälle aus #2332. BOTUSDT am 07.09.2026 wegen unvollständiger Minutenabdeckung oder abweichender Eröffnung in allen Varianten ausgeschlossen. Symbolalter wie #2332 nach archiviertem Ersthandel. Umsatz D−6 bis D−2, Tiefe kleinere Buchseite ±1 % letzter gemeinsamer Vortagssnapshot. Fehlende Tiefe sperrt nur Buchfilter.
- minutes.py mit Index 0 bis 7 prüft 7.200 aufeinanderfolgende Binance USD-M Minuten pro Fall. Hoch mindestens 110 % des Einstiegs, Dezimalvergleich. m ist der erste Treffer ab Minute null, o/h dessen Open und Hoch, n das Folge-Open. Ausführung zum Maximum aus Schwelle, o und n, im Hochstress zusätzlich h. Bei letzter Minute n gleich geplantem Ausstieg. Keine Garantie realer Ausführung.
- python freeze.py QUELLORDNER erwartet lokale paths0.jsonl bis paths7.jsonl aus dem Minutenlauf und im Quellordner events2329.csv sowie extra0.jsonl bis extra7.jsonl aus Lauf 51430150730. Funding zu Markkursen nach Einstieg bis einschließlich Folge-Open bzw. regulärem Ende. total und earned sind die Beträge für Halten und Stoppen. Das Vorzeichen gilt für Short. Roharchive zeitlich begrenzt.
- Optional python compare.py QUELLORDNER mit scripts/audit2333 von Claude im Importpfad. Beide Ausführungswerte für 235 Treffer und beide Fundingbeträge für alle 549 Fälle stimmen überein. Das prüft Abrechnung und Ausführung auf denselben Eingangsdaten. Die Datenerhebung wurde nicht unabhängig wiederholt.
