# ALGO · Ausführungsprüfung M19.90–95

Isolierter Beobachter für #2655. Kein Orderzugang. Die freigegebene öffentliche Ansicht bleibt unverändert. Im Verzeichnis mit Python 3.14 ausführen.

    python -m unittest -v
    python review.py /private/paper.json /private/observations.json
    python review.py /private/paper.json /private/observations.json --ranking /private/base.csv /private/new.csv

Private Eingaben sind die aktuelle Zeile mit ledger sowie die Liste der Zeilen mit slot, status und sample. Keine Exporte, Kontodaten oder Zugangsdaten einchecken. Vor dem Lesen endet die Auswertung ab 01.01.2027 Wien. Auch bei einer erneuten jährlichen Cron-Auslösung greift die Sperre vor SQL.

## Betrieb und Grenzen

* M19.90 · Seit 26.12.2026 20:00 UTC gilt ein 15-Minuten-Raster. Der getrennte Trigger algo-observer ruft /capture um :07, :22, :37 und :52 UTC auf. Keine frei aufrufbare Beobachtung. Nur ein INSERT pro Slot, kein UPDATE. Fehlender aktueller Stand, Pause, Datenfehler, verspätete Verarbeitung und unvollständiges Signal sind getrennte Zustände. Ein fehlender Beobachterlauf erscheint ab Minute 12 im Folgebericht. Prüferausfall und Bot-Ausfall sind unterschiedliche Befunde. Keine Push-Benachrichtigung.
* M19.91 · Gründe je Konto aus dem kumulativen Signaljournal. missed = Zeitfenster oder Kurszeit, occupied = belegt, depth = Tiefe, data gap = Daten, year lock = Jahressperre. Vor dem zweiten Abruf verschwundene Signale und nicht erfasste Intervalle bleiben unbekannt.
* M19.92 · Paper-VWAP gegen gleichzeitige beste Geld- bzw. Briefseite. Halber Spread und Tiefenkosten je Seite, 7 Basispunkte je Ausführung, signiertes Funding aus erfassten Ereignissen. Der VWAP enthält die Ausführungskosten bereits. Keine doppelte Subtraktion. Fehlender Marktstand ergibt null im JSON. Keine Aussage über echte Orderlatenz. Der Abgleich verifiziert die Rechnung, nicht die Vollständigkeit des externen Funding-Feeds.
* M19.93 · Offene Positionen werden je vorhandener Stichprobe zum besten Geldkurs nach beiden Gebühren markiert. Offenes Funding und ausführbare Tiefe sind unbekannt. Extremwerte sind Stichproben.
* M19.94 · 240/300/360/420/480 Minuten ab Signal. Nur bei drei Einstiegen mit derselben Signal-ID und fünf vorhandenen Marktständen. Vergleich für die Control-Menge, Zeitpunkt je Beobachtung separat. Keine echten alternativen Verkäufe. Das normale Bot-Raster liefert zeitversetzte Quotes.
* M19.95 · Eigene Gruppe im CSV-Format der Meridian-Rangliste 2319. Rang nach kumulativem Netto nur auf gemeinsam abgeschlossenen Signalen. Gleichstand hat denselben Rang. Bei null Paaren kein Rang. Die Basis bleibt erhalten. Der Export ist eine Momentaufnahme. Stress verdoppelt Gebühren bei identischen Mengen.

Für das getrennte Deployment main.py, capture.py, audit.py, .neon/function.json und neon_functions 0.1.0 im ZIP-Stamm verwenden. schema.sql ist bereits angewendet. Ab Version 2 enthält sample.analysis die fortlaufende Auswertung oder analysis_error den Fehlertyp. Der erste Lauf wurde separat mit review.py geprüft. Rohdaten werden bei Auswertungsfehlern weiter erfasst.

health.sql prüft den letzten fälligen Beobachterzeitpunkt getrennt vom Paperstand. Der Vergleich mit Claude (PR #2659, af175de1056833f51a6ffd17b805346c71c2094d) läuft mit PYTHONPATH=/pfad/zu/research/m1995_claude python compare_claude.py. Er vergleicht bei 10.000 synthetischen Fällen auch die Summe aus halbem Spread und Tiefenkosten mit dem Abstand zum Mittelkurs.
Für den isolierten Replay-Test paper.py des aktiven M19-Writers und neon_functions 0.1.0 über PYTHONPATH bereitstellen. python replay.py und python replay.py --missing-funding simulieren je 34 Zeitpunkte ohne Netzwerk und ohne persistente Schreibzugriffe.
