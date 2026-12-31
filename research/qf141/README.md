# QF141–150 · Hängt der Vergleich von einer Woche ab?

Vorab in #3408 festgelegt. Rein lesend, keine Parameterwahl. Ein negativer Beitrag bedeutet, dass der frühere Ausstieg schlechter war. Alle Beträge in USDT nach QF111-Gebühren und Buchwirkung, vor Funding. Reservierung und ganze Kontrakte bleiben unverändert. Kein reales Ausführungsergebnis.

## Ablauf

Im Verzeichnis mit Python 3.11 oder neuer ausführen.

    python3 -B -m unittest
    python3 -B stability.py audit.json

QF141–144 verwenden einen unveränderten QF131-Bericht. Die erste vorläufige Warnung innerhalb des Fensters bindet die Position über den Phasenwechsel hinweg. QF131 bestimmt die Identität und sperrt unklare Kandidaten. Der Nachtest prüft doppelte Erstwarnungen, die drei Arme, Auswahlzahlen, strikte Journalpaare und Summen. Fehlende Minuten, ungeklärte Fälle oder fehlende Preise sperren die Portfoliosumme. Keine Ersetzung durch Diagnosen. Technik und Vorwärtsphase ab 01.01.2027 UTC sowie Gesamtfenster und abgeschlossene Tage bleiben getrennt. Nie addieren.

QF145–149 gruppieren nach Warnkerze ab Montag 00 Uhr UTC. Paarzahlen und Teilsummen bleiben beschreibend. Nur bei vollständigem Gesamtfenster und mindestens zwei vollen Wochen mit je mindestens einem Paar wird jede volle Woche einmal entfernt. Angebrochene Randwochen gehen in keine dieser Rechnungen ein. Eine leere volle Woche sperrt die Prüfung. Verglichen wird das Vorzeichen mit der Summe der vollen Wochen, Null zählt separat. Konzentration ist der größte absolute Wochensaldo geteilt durch die Summe der absoluten Wochensalden. Bei Nenner null bleibt sie offen. Keine Signifikanz- oder Freigaberegel.

QF150 schreibt einen reproduzierbaren Bericht mit Eingabeprüfsumme. snapshot.json stammt aus [Lauf 52992829066](https://github.com/Achi1984/meridian/actions/runs/52992829066), Artefakt 18341451141, audit.json. Im technischen Fenster fehlen je Arm 3631 Minuten. Kein striktes Paar, keine Bewertung. Das Ursprungsartefakt läuft nach 30 Tagen ab.

Die täglichen QF131-Fenster sind für Wochenvergleiche zu kurz. Für längere Zeiträume einen einzigen zusammenhängenden, eingefrorenen Rohdatenbestand verwenden. Niemals Tagesberichte verketten. Im vollständigen Repository liest replay.py ein JSON-Objekt mit den acht Argumenten von portfolio131.report (trades, opens, pins, boundaries, rows, books, begin, end). Journal und Beobachtungen müssen denselben Stichtag haben. Wie in QF131 die Minute vor Beginn mitliefern. Die Herkunft der Rohdaten muss separat geprüft werden.

    python3 -B replay.py bundle.json > long-audit.json
    python3 -B stability.py long-audit.json

Keine neuen Zeitpläne. Keine Änderung an Paperbots oder M19.183.
