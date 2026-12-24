# M13.42 · Warum 36 Verluste über Plan lagen

Bei 138 Abschlüssen der Tag-7-Basis aus #2366 mit 10 Basispunkten je Seite gab es 66 Stopps. Bei 36 davon überschritt der Nettoverlust das geplante Budget. Diese 36 Positionen verloren 238,04 USDT bei 213,46 USDT geplantem Risiko. Von den **24,58 USDT Mehrverlust** entfielen 15,95 USDT (64,9 %) auf schlechtere Ausstiegspreise inklusive 0,016 USDT zusätzlicher Gebühren und 8,63 USDT (35,1 %) auf Funding nach Gutschriften.

| Belastung über Plan | Fälle | Mehrverlust in USDT |
|---|---:|---:|
| Schlechterer Stoppkurs, Funding neutral oder günstig | 21 | 11,42 |
| Nur Funding | 6 | 3,11 |
| Schlechterer Stoppkurs und belastendes Funding | 9 | 10,06 |

Die Zeilen sind einzeln gerundet. Bei elf Fällen minderte eine Fundinggutschrift den Verlust. Der Median der Überschreitungen lag bei 0,21 USDT. Die fünf größten Fälle verursachten 60,95 % der Überschreitungssumme. Bei FHEUSDT am 19.04.2025 standen 12,80 USDT Verlust einem Planwert von 6,08 USDT gegenüber. Bei CFGUSDT entfielen 2,45 der 3,34 USDT Überschreitung auf Funding.

## Methode und Grenzen

Im Verzeichnis half erzeugt `python excess.py` aus den archivierten fills.part-Dateien im Nachbarordner seven, den dortigen Minutenpfaden raw0–7.gz und den Tageskursen und Fundingdaten days0–7.csv sowie extra0–7.jsonl im übergeordneten Verzeichnis die Tabelle excess.csv. Die fünf synthetischen Kontrollen laufen mit `python -m unittest test_excess`.

Die Berechnung übernimmt die ausgewählten Positionen und Größen. Sie bestimmt ohne Import der Kontosimulation die erste Stoppberührung, den gemäß Modell ungünstigsten Kurs aus Schwelle, Minutenopen und Folgeopen sowie Gebühren und Funding bis einschließlich Ausstieg. Sie gleicht alle 138 Zeitpunkte, Ausstiegsarten, Planbeträge, Gebühren, Fundingbeiträge und Nettoergebnisse auf 0,00000001 USDT ab. Der Mehrverlust ist der Aufpreis zur Stoppschwelle für die ursprüngliche Stückzahl zuzüglich der darauf entfallenden Gebühr abzüglich des empfangenen Fundings. Negative Werte in funding_cost sind Gutschriften. Der Rest liegt innerhalb der Toleranz. Der Kursaufschlag beschreibt das historische Minutenmodell und ist keine Messung realer Börsenausführungen.
