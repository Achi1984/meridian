# QF151–160 · Wo fehlen Beobachtungen?

Vorab #3416. Nur Auswertung. QF131 und QF141 bestimmen weiterhin Auswahl, Gebühren, Reservierung, Phasen und Wochenstabilität. Keine Schätzung fehlender Minuten, keine Wiederanlage.

## Befund am 31.12.2026

[QF131-Lauf 52992829066](https://github.com/Achi1984/meridian/actions/runs/52992829066), 29.12. 00:00 bis 31.12. 15:42 UTC exklusiv. Die sieben in manifest.json unter original aufgeführten Archive reproduzieren alle QF131-Abdeckungszähler. Das ist ein Abgleich der Zähler, kein Beweis der Vollständigkeit des gesamten GitHub-Bestands.

| Messwert | Ergebnis je Arm |
|---|---:|
| Erwartete Minuten | 3822 |
| Vor erster verfügbarer Zeile | 3630 |
| Lücken im erfassten Abschnitt | 0 |
| Fehlende Minute am Ende | 1 |
| Verwendete Modellminuten | 191 |
| Zusätzliche überlappende Zeilen im gemeinsamen Strom | 34 |
| Buchanfragen nur vor oder bei Modellempfang | 115 |
| Beidseitige Ein-Kontrakt-Proben nach Empfang in derselben Minute | 76 |

Die erste vorliegende Modellminute ist 12:30 UTC am 31.12. Die Ursache der früheren Abwesenheit lässt sich daraus allein nicht bestimmen. Zwei nachgelieferte Archive decken zusätzlich 15:41 UTC ab. Dieser Vergleich verändert keine ursprüngliche Auswahl und keine Preise. Die 115 zeitlich zu frühen Buchproben erklären sämtliche strikten no_book-Fälle der Minutenprüfung. Die 76 gültigen Proben belegen keine Ausführung einer ganzen Position. Es gibt kein striktes Journalpaar und keine vollständige Woche. Die Ergebnisse der drei Arme nicht summieren.

## Verfahren und Reproduktion

QF151–154 nutzen das halboffene Minutenraster, je Minute die früheste Probe nach QF91, je Arm fehlende Zeilen, ausdrückliche Lücken, ungültige Empfangszeiten und Serien. Ein komplett leeres Fenster zählt nur als Anfangslücke. Unbrauchbare Umschläge oder widersprüchliche gleichrangige Proben brechen die Auswertung ab.

QF155–157 prüfen die Schnittmenge aller drei Arme und den Zeitpunkt der Buchanfragen. Bei ungültigen Modellzeiten oder Abweichung der Abdeckungszähler bleibt die Stabilität gesperrt. Die strikten Journalpaare des fixierten Berichts werden von QF141 geprüft. Nur replay151.py berechnet aus dem Journal auch die Paare neu.

QF158–160 zeigen Sperrgründe je UTC-Woche ab Montag. Das Gesamtfenster muss die QF141-Prüfung bestehen. Mindestens zwei volle Wochen mit Paaren sind für die Stabilität erforderlich. Randwochen werden nicht ergänzt. Der Phasenschnitt am 01.01.2027 UTC bleibt bestehen.

Im vollständigen Checkout ab #3413 mit Python 3.11 oder neuer in diesem Verzeichnis ausführen.

    python3 -B -m unittest
    python3 -B gaps.py audit.json ARCHIVE manifest.json > result.json
    diff snapshot.json result.json

audit.json stammt aus Artefakt 18341451141. ARCHIVE enthält ZIP-Dateien mit den Namen aus manifest.json. Die Ziffern zwischen dem ersten und zweiten Bindestrich bezeichnen den GitHub-Run. Aufbewahrung der Artefakte begrenzt. Vor Erstellung eines neuen Manifests geplante Erstläufe auf main und GitHub-Prüfsummen kontrollieren. Die Diagnose prüft lokale Hashes, Dateinamen und Quellkennungen.

Für längere Fenster genau einen fixierten QF131-Journalstand mit trades, opens, pins, boundaries, begin und end verwenden. Alle zugehörigen Erstarchive einschließlich einer Minute Vorlauf in original eintragen, SHA-256 des Journals unter journal. Der Replay verwendet keine nachträglichen Archive aus later.

    python3 -B replay151.py journal.json ARCHIVE long-manifest.json

Keine Verkettung überlappender Tagesberichte. Keine Änderungen an Sammlern, Zeitplänen, Bots oder M19.183.
