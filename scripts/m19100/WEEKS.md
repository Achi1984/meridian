# M19.110–115 · Wie stark hängen OI und Adaptive von einzelnen Wochen ab?

[Vorabplan #2678](https://github.com/Achi1984/meridian/issues/2678) · [Alle 132 Auswertungen](weeks.csv) · [Claude #2679](https://github.com/Achi1984/meridian/issues/2679)

**Entscheidung vom 26.12.2026** Keine der fünf Varianten erreicht die vorab festgelegten Anforderungen. Beide Paperbots unverändert beobachten. Keine Parameter nachjustieren. Die Varianten handeln denselben ALGO-Markt mit denselben Einstiegssignalen. Unterschiede beim Ausstieg reichen 2026 nicht aus, um die Gewinnwochen zu verteilen.

## Was die Konten gemeinsam haben

Über 2022–2026 stimmen vier der fünf besten Wochen überein, im separaten Lauf 2026 alle fünf. Bei 7 Basispunkten je Seite sind es 2026 die Kalenderwochen 6, 9, 14, 49 und 51. Bei 14 Basispunkten ersetzt Woche 46 die Woche 51. Die Rangfolge kann sich unterscheiden. Die folgenden Beträge sind simulierte Nettoergebnisse in USDT bei 14 Basispunkten pro Seite. Die letzte Spalte zeigt den Drawdown auf Basis geschlossener Positionen vor dem Wochenausschluss.

| Variante | 2022–26 ohne Top 5 | 2026 netto | 2026 ohne eigene Top 5 | 2026 ohne gemeinsame Top 5 | Drawdown 2026 |
|---|---:|---:|---:|---:|---:|
| OI | 133,32 | 66,95 | −81,59 | −81,59 | 10,15 % |
| OI mit Spannenregel | 141,42 | 64,23 | −81,58 | −81,58 | 10,17 % |
| OI nach Verlust halbiert | 14,44 | 82,12 | −45,15 | −35,28 | 6,10 % |
| Adaptive | 135,80 | 92,05 | −49,85 | −49,85 | 9,44 % |
| Adaptive mit Spannenregel | 129,25 | 89,37 | −49,85 | −49,85 | 9,46 % |
| Adaptive nach Verlust halbiert | 43,56 | 74,74 | −45,72 | −35,86 | 7,62 % |
| 500 OI + 500 Adaptive | 158,82 | 79,42 | −65,72 | −65,72 | 9,75 % |

Die Halbierung nach Verlust verbessert den OI-Rest 2026 um 36,45 USDT. Im Gesamtlauf sinkt dieser Rest dagegen von 133,32 auf 14,44 USDT. Eine konstante Quote in Höhe der mittleren Verlustregel-Quote ergibt dort 102,21 USDT. Das spricht gegen eine Übernahme. Beim Mix bleibt nach Entfernung der fünf eigenen Spitzenwochen im Gesamtlauf mehr übrig. Bei Entfernung der gemeinsamen fünf Wochen übertrifft Adaptive mit 184,80 USDT den Mix mit 158,82 USDT.

Bei 7 Basispunkten pro Seite bleiben 2026 ohne die fünf eigenen Spitzenwochen für OI −55,55 und für Adaptive −23,75 USDT übrig. Der Ausfall weniger Gewinnwochen reicht für ein negatives Ergebnis. Bei 14 Basispunkten unterschreitet OI bereits ohne die zwei stärksten Wochen null, Adaptive ohne die drei stärksten. Diese zusätzliche Auswertung ist beschreibend.

## Vergleichbarkeit und Grenzen

- M19.108 mit 1.000 USDT, Zehnerlosen, Funding und Gebührenreserve. Der Mix hat zwei getrennte 500-USDT-Konten mit je 500 USDT Obergrenze. Zeitgleiche Ergebnisse werden vor der Drawdown-Berechnung zusammengefasst. Beim Mix zählen zwei Verkäufe getrennt. Es handelt sich nicht um unabhängige Stichproben.
- Die Spannenregel verwendet die fünf abgeschlossenen Minuten vor dem Einstieg. Faktor min(1, 0,02 / (Hoch / Tief − 1)), bei null Spanne eins. Die Verlustregel halbiert nur nach dem letzten abgeschlossenen Verlust. Verkauf vor Neukauf. Der Faktor gilt für den kleineren Wert aus Kontostand und Obergrenze vor Gebührenreserve und Losrundung.
- Die mit fixed bezeichneten Kontrollen verwenden als konstante Quote den Mittelwert der Faktoren des jeweiligen Laufs. Sie sind nur nachträgliche Vergleiche. Die tatsächlich investierten Beträge können wegen Kontoverlauf und Losrundung abweichen.
- Signaljahre UTC mit Neustart, Gesamtlauf ohne Neustart. Wochen nach ISO-Verkaufszeit UTC. Eigene Top 5 nach Netto, gemeinsame Top 5 nach Summe beider ungekürzter Basiskonten pro Kostenstufe und Zeitraum. Bei Gleichstand zuerst frühere Woche. Entfernung nachträglich ohne Neuberechnung der Positionsgrößen.
- Die fünf ausgeschlossenen Wochen betreffen im Gesamtlauf 5 von 74 aktiven Wochen und 2026 5 von 21. 2023 bleibt sogar nur eine von sechs Wochen. Vergleiche deshalb primär innerhalb desselben Zeitraums. Reale Ausführungskosten sind noch nicht belegt.
- Freigabe erfordert bei 7 und 14 Basispunkten jeweils im Gesamtlauf und 2026 positive eigene und gemeinsame Reste, eigenen Rest über Basis und fixer Größenkontrolle, mindestens 90 % Basisnetto und keinen höheren realisierten Drawdown. Mix gegen beide Basen. Kein Kandidat erfüllt alle Bedingungen.

## Prüfung und Reproduktion

Beide archivierten Eingabesätze erzeugten identische Ausgaben. Claude prüfte die Wochenaggregation auf den übergebenen Ergebnissen. Eine separate Dezimalrechnung prüfte die sieben Konten für 2026 bei 14 Basispunkten ab den Ausgangsdaten. Jahresgrenze Wien. Keine 2027-Marktbeobachtungen.

    python -m unittest test_weeks
    python weeks.py /path/scripts/m198 /tmp/m194/ALGO_bars.json /tmp/m195/paths > weeks.json
    python weeks_csv.py < weeks.json > weeks.csv
    PYTHONPATH=/path/research/m19115_claude python cross115.py /path/scripts/m198 /tmp/m194/ALGO_bars.json /tmp/m195/paths
