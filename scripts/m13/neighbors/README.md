# M13.21 bis M13.25 · Listingalter und gemeinsames Konto

[Vorabregeln #2355](https://github.com/Achi1984/meridian/issues/2355) · [Claude #2356](https://github.com/Achi1984/meridian/issues/2356) · [Kontorechnung](engine.md) · [Acht Vorlagen und zwei angepasste Prompts](prompts.md)

**Keine Variante erfüllt die Kriterien.** Explorative historische Untersuchung bis einschließlich 30.11.2026 UTC. Keine Änderungen an laufenden Systemen. 2027 ist reserviert. Kein laufender Datensammler.

## Ergebnisse auf je 1.000 USDT

Netto je gesamtem Simulationslauf, keine Jahresrenditen. Jede Position hat einen Volatilitätsstopp und maximal fünf Tage Laufzeit. Beim ersten Erreichen einer Stoppdistanz im Gewinn am Minutenschluss wird die Hälfte am übernächsten Open geschlossen. BTC-Änderung anhand der Eröffnungen von D−31 bis D−1. Einstieg Short unter −5 % und Long über +5 %. 10 Basispunkte je Seite inklusive modellierter Slippage und separate Fundingzahlungen. Stress entfernt die fünf besten positiven Einstiegswochen aus dem Lauf mit doppelten Kosten ohne Kapital neu zu verteilen.

| Regel | Trades | Netto | Max. Rückgang | 20 bp | Stress |
|---|---:|---:|---:|---:|---:|
| Short Tag 55 | 114 | +18,31 | 4,29 % | +9,83 | −47,07 |
| Short Tag 60 | 114 | +48,74 | 4,97 % | +39,55 | −50,46 |
| Short Tag 65 | 123 | +19,06 | 4,25 % | +9,68 | −59,07 |
| Tag 60 mit Reduktion | 114 | +44,30 | 4,49 % | +35,12 | −44,74 |
| Tag 60 mit Reduktion nur bei fallendem OI | 114 | +38,07 | 4,79 % | +29,11 | −54,08 |
| Long Tag 90 | 143 | +11,25 | 6,65 % | +4,54 | −75,43 |
| Short 60 und Long 90 gemeinsam | 257 | +92,63 | 6,98 % | +66,59 | −48,03 |

### M13.21 · Nachbartage

Das Vorzeichen bleibt gleich. Die Höhe des Gewinns schwankt stark. Bei neuem Start bis Ende 2023 erzielten Tag 55, 60 und 65 jeweils +8,21, −1,20 und −21,83 USDT bei 23, 22 und 24 Trades. Ab 2024 waren es +10,02, +49,99 und +41,80 USDT. Das Listingalter zählt ab dem ersten beobachteten Handel des Binance-USD-M-Kontrakts aus dem Register #2329. Kalender, Marktphase und Zusammensetzung können je Alter abweichen. Damit lässt sich kein optimaler Tag belegen.

### M13.22 und M13.23 · Squeeze und Open Interest

Für 168 Tag-60-Fälle lagen 241.094 positive Fünfminutenwerte vor. Für die 162 Fälle mit vollständiger #2354-Historie waren es 233.030 von 233.280 möglichen Werten. Bei allen 60 vor Stopp, regulärem Teilgewinn und Ablauf wirksamen Erstalarmen waren beide Werte verfügbar. 19 zeigten fallendes OI. Auf dem Konto blieben nach Platz- und Korrelationsprüfung 45 Alarme, davon 16 mit fallendem OI. Siehe oi.csv und die Einzeljournale.

Bei geplanter Ausführung in Minute t wird bei t−1 entschieden. Der neuere Messpunkt ist das letzte Fünfminutenraster bis einschließlich t−6. Der ältere liegt exakt 15 Minuten davor. Keine Fortschreibung. Die fünf Minuten Verzögerung sind eine Modellannahme. Die historischen Dateien belegen keinen konkreten Publikationszeitpunkt. Fallendes OI belegt für sich keine Liquidation.

Ohne OI-Bedingung wurde 45-mal halbiert und dreimal wieder aufgebaut, mit OI-Bedingung 16-mal halbiert und nie wieder aufgebaut. Zusätzlich zum Kurskriterium gilt beim Wiederaufbau das anfängliche Risikobudget einschließlich der weiteren Gebühren. Eine Reduktion kann daher bis zum Ende bestehen bleiben. Die Budgetüberschreitungen fielen von 16 auf 10 bzw. 14. Der schlechteste Verlust betrug 6,79 USDT in der Basis, 5,29 mit Reduktion und 6,73 mit OI. Die einfache Reduktion senkte das Risiko bei geringerer Nettosumme.

### M13.24 und M13.25 · Long und gemeinsames Portfolio

Long allein erzielte bei separaten Starts +47,04 bis 2023 und −29,29 USDT ab 2024. Das gemeinsame Konto kam auf +45,79 und +50,96 USDT, im kombinierten Stress auf −45,03 und −51,27. Ein grenzüberschreitender Trade zählt nur im Gesamtlauf. Keine Liquidationen oder permanenten Sperren. Kein Lauf bestand die Stressregel in beiden Blöcken.

Der Abgleich sizing.csv findet identische 257 Einstiege, Haltedauern und Nettoergebnisse pro Nominaleinheit im gemeinsamen Konto und in der Vereinigung der getrennten Läufe. Der Unterschied von +32,64 USDT zur Summe entstand durch die Größenänderungen im gemeinsamen Kontopfad. Long trug +51,02 und Short −18,38 USDT Differenz bei. Zwei separate Konten binden zusammen doppelt so viel Startkapital. Dies ist eine Ergebniszerlegung, kein Vergleich gleicher Gesamtkapitalrenditen.

## Datenqualität und Reproduktion

Vom vorab bestimmten Kalender mit 673 Kandidaten sind 17 Fälle in excluded.csv dokumentiert. Tag 55 umfasst 161 von 164, Tag 60 unverändert 162 von 168, Tag 65 umfasst 160 von 165 und Tag 90 umfasst 173 von 176. Es gibt keine Auswahl anhand der Verfügbarkeit am nächsten Listingalter. Der frühere Tag-60-Datensatz bleibt zum Vergleich unverändert. Die neuen Kohorten prüfen benötigte Minutenpreise und Zahlungen bis zum Ausstieg. Unbewertbare Fälle werden separat protokolliert. Der rückblickende Ausschluss kann die Ergebnisse verzerren, insbesondere bei Delistings. Sie sind deshalb keine vollständige Simulation aller damals verfügbaren Signale.

Eingaben wie in #2354 plus acht Dateien je historischem Lauf. Die Checksummen sind in neighbor.sha256 gespeichert. Die einmalige GitHub-Aktion wurde anschließend aus dem Zweig entfernt.

- [Kurse und Funding](https://github.com/Achi1984/meridian/actions/runs/51445816116) in neighbor0.gz bis neighbor7.gz. Die fehlerhaften ursprünglichen OI-Zeilen werden vollständig ersetzt.
- [Korrigierte OI-Archive](https://github.com/Achi1984/meridian/actions/runs/51446646269) in neighbor_oi0.gz bis neighbor_oi7.gz. Die CSV-Kopfzeile wird direkt aus dem Text gelesen.
- [Unvollständige Kursreihen](https://github.com/Achi1984/meridian/actions/runs/51446857899) in neighbor_extra0.gz bis neighbor_extra7.gz für die Nachprüfung früher Stopps. Volle Archive können zeitlich befristet sein. Die Erfassung ist mit collect2355.py, Index 0 bis 7 und Batch prices, oi oder extra nachvollziehbar. Neu geladene Archive haben eigene Prüfsummen.

Mit Python 3.12, NumPy 2.3.5 und pandas 2.2.3 im Verzeichnis neighbors ausführen. DATEN enthält auch die bisherigen Eingaben aus #2354. Der Kontolauf prüft sechs Basisläufe und rechnet alle Teilstrecken separat nach.

- python study25.py DATEN independent
- python sizing.py
- python check25.py
- python -m unittest
- python -m unittest discover -s independent

Claude-Lauf 51445861377 lieferte die unabhängige OI-Formel. Für jeden Tag-60-Kurspfad wurden die Rasterpaare und die realen Alarmzeiten verglichen. An die Referenz werden nur die zwei angeforderten Messzeiten übergeben. Die Referenz prüft weder die Kontosimulation noch den Datenanbieter. 979 Journalzeilen sind überlappende Simulationen der sieben Hauptläufe und keine 979 unabhängigen Trades.
