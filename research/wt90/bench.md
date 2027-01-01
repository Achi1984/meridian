# WT71–75 · Bestehende ALGO-Signale als Vergleich

## WT71 und WT72 · Unveränderte Einstiege

Die archivierten Signalbedingungen in [ALGO 120](https://github.com/Achi1984/meridian/blob/5e91fc79d03ded703b20a8a09414698ffdb38898/scripts/reversal120/paper.py) und [ALGO 240](https://github.com/Achi1984/meridian/blob/5e91fc79d03ded703b20a8a09414698ffdb38898/scripts/reversal240/paper.py) sind identisch. Die letzte abgeschlossene Viertelstundenkerze muss ein Hoch von mindestens 102 % des Eröffnungskurses vor vier Balken erreicht haben. Ihr Schluss muss unter ihrer Eröffnung und bei höchstens 99,5 % des Hochs liegen. Das Volumen muss mindestens das 1,5-Fache des Medians der 96 vorherigen Kerzen betragen. Die Tupelimplementierung in bench.py stimmte auf 4.903 synthetischen Testzeitpunkten mit der archivierten Funktion überein, darunter 881 Einstiegssignale.

Long zum Folge-Open, Verkauf nach acht oder sechzehn Balken. Ein neuer Einstieg ist am Verkaufs-Open wieder möglich. Die Referenzen enthalten keinen zusätzlichen BTC-Filter, keinen vorzeitigen Ausstieg und keinen Stop. Offene Positionen werden nicht über ein Testende hinaus zugelassen. Bei einem fehlenden Fundingtermin entfällt die Abrechnung, die Belegung bleibt erhalten.

## WT73 und WT74 · Nominal und Kosten

bench.py verwendet die ALGO-Preise und Fundingtermine aus WT90. Die erste Größenrechnung verwendet wie der Fehlausbruch ein Nominal von zwei Dritteln des jeweiligen Guthabens. Gleicher Kapitaleinsatz bedeutet hier unterschiedliches Verlustrisiko, weil beide Zeitreferenzen ohne Stop laufen. Die zweite Größenrechnung mit vollständiger Wiederanlage des gesamten Kontos dient der historischen Gegenprüfung. Beide starten bei 150 USDT und berücksichtigen 7 bzw. 14 Basispunkte je Seite sowie Funding nach Einstieg bis einschließlich Ausstieg. Die Positionsobergrenze der laufenden Paperkonten ist in dieser historischen Referenzrechnung nicht aktiv. Das ungefilterte Archivsignal ist von den adaptiven Maker-/Taker-Vergleichen aus QT560 zu unterscheiden.

## WT75 · Gegenprobe auf bekanntem Zeitraum

Der [Archivvergleich #3524](https://github.com/Achi1984/meridian/blob/5e91fc79d03ded703b20a8a09414698ffdb38898/research/btc21-30/transfer.csv) liefert folgende Sollwerte für Januar bis November 2024, Handelsrichtung Long, ohne BTC-Filter, ohne Verzögerung, vollständige Wiederanlage. Die zusätzliche Zeile check24 übernimmt ausschließlich für diese Gegenprobe die dortige Einschränkung auf Ausstiege mit weiteren 30 Minuten Reserve vor dem 1. Dezember. Die Jahresauswertung 2024 enthält dagegen den Dezember.

| Haltedauer | Abschlüsse | Gewinne bei 7 bp | Endstand 7 bp | Endstand 14 bp | 7 bp ohne November |
|---|---:|---:|---:|---:|---:|
| 120 Minuten | 154 | 77 | 188,3070 | 151,7539 | −20,20 % |
| 240 Minuten | 123 | 60 | 223,3227 | 187,9881 | −21,90 % |

Die Endstände sind von den archivierten prozentualen Renditen auf 150 USDT umgerechnet. Das Weglassen des besten Monats erklärt die Konzentration im alten Vergleich. Der Stresstest von WT90 entfernt stattdessen die jeweils drei besten UTC-Einstiegstage. Die beiden Kennzahlen haben verschiedene Bezugsgrößen.
