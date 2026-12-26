# M19.116–117 · ALGO-Verlustwochen und Marktphase

**Entscheidung** Keinen der vier positiven Marktfilter übernehmen. In allen 32 Vergleichen mit der jeweiligen ungefilterten Basis verfehlt die Variante die vorab gesetzten Kriterien. Die umgekehrte Regel wäre eine neue Hypothese und wurde hier nicht nachträglich optimiert.

## M19.116 · Gemeinsame Verluste

Bei 14 Basispunkten pro Seite fiel jede Adaptive-Verlustwoche zugleich in eine OI-Verlustwoche. Über die gesamte Historie waren 32 von 35 OI-Verlustwochen gemeinsam, ab 2024 waren es 24 von 26 und 2026 waren es 10 von 11. Die zehn gemeinsamen Verlustwochen 2026 summierten sich bei OI auf −116,10 und bei Adaptive auf −117,32 USDT.

| Vor dem Einstieg, 2026 bei 14 bp | 10 gemeinsame Verlustwochen | 10 gemeinsame Gewinnwochen |
|---|---:|---:|
| BTC über 24 Stunden | +1,02 % | −0,28 % |
| ETH über 24 Stunden | +1,39 % | +0,04 % |
| Anteil positiver Vergleichscoins | 82,50 % | 46,25 % |
| Anteil mit mindestens zwei positiven Kriterien | 70 % | 45 % |
| ALGO-Spanne der ersten fünf Minuten | 0,71 % | 0,71 % |

Die Gewinne und Verluste bestimmen hier nachträglich die Gruppen. Diese Beschreibung ist kein Nachweis einer Vorhersage. Pro ISO-Verkaufswoche UTC zuerst Mittelwerte der Einstiegsmerkmale, dann gleicher Anteil jeder aktiven Woche. 2026 stimmen die Merkmale beider Konten in den gemeinsamen Gruppen überein. Ab 2024 war die Marktbreite in gemeinsamen Verlustwochen ebenfalls höher als in gemeinsamen Gewinnwochen (68,75 % gegenüber 57,36 %). Die kleinere Stichprobe 2026 ist darin enthalten.

## M19.117 · Filter vor dem Einstieg

| 2026 netto in USDT bei 14 bp | OI | Adaptive |
|---|---:|---:|
| Basis | +66,95 | +92,05 |
| BTC positiv | −53,17 | −36,06 |
| ETH positiv | −39,87 | −22,67 |
| Mindestens drei von vier Vergleichscoins positiv | −25,65 | −20,02 |
| Mindestens zwei der drei Kriterien erfüllt | −35,79 | −18,51 |

Im Lauf ab 2024 sank der Rest nach Ausschluss der fünf besten Wochen mit der Mehrheitsregel von +102,90 auf −295,29 USDT bei OI und von +118,40 auf −178,01 USDT bei Adaptive. Die vier Einzelmärkte ADA, DOGE, SOL und XRP bilden nur einen Ausschnitt der Marktbreite ab. Die Auswahl ist vorgegeben.

## Methode und Dateien

- [loss120.csv](loss120.csv) enthält die Ergebnisse nach Vorzeichen und Konto für alle eigenen und alle gemeinsamen Wochen. Die Marktmerkmale liegen ab 2024 vor. Die Spalte with_market zählt vollständig abgedeckte Wochen, two_of_three ist als Anteil von 0 bis 1 angegeben.
- [regime120.csv](regime120.csv) enthält 44 Zeilen einschließlich der Basiskonten. own_ex5 entfernt die fünf besten Wochen der Variante, base_ex5 die Topwochen der zugehörigen ungefilterten Basis. passes bezieht sich auf den jeweiligen Einzelvergleich. Für die Basis hat dieses Feld keine Entscheidungsfunktion.
- Renditen der Binance-Perpetuals anhand abgeschlossener 15-Minuten-Kerzen zum Signalzeitpunkt und exakt 24 Stunden zuvor. Strikt positive Renditen zählen. Die vorliegende Reihe beginnt am 1. Januar 2024 und endet am 20. Dezember 2026. Ab 2024 sind alle 85 Signale abgedeckt, davon 28 im Jahr 2026. Vor 2024 nur Basisdiagnose.
- Alle Signale werden zuerst gefiltert, danach wird das Konto mit 1.000 USDT und dem bisherigen M19.115-Modell neu simuliert. Abgelehnte Einstiege können Plätze freigeben. Der simulierte Ausstiegstakt bleibt für denselben Trade gleich. Getrennte Neustarts ab 2024 und 2026. Drawdown auf geschlossenen Positionen. Keine Änderungen am Betrieb.
- Aus dem Verzeichnis mit weeks.py ausführen. NumPy und die ursprünglichen Archivordner m198out, m194, m195, m193 und m195transfer werden benötigt. Die Jahressperre Wien bleibt aktiv.

    python regime120.py /tmp
    python -m unittest test_regime120
