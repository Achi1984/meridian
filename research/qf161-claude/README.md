# QF161–164 · Zeitfolge der Signalbücher (#3424)

Unabhängige Python-Referenz mit synthetischen Tests. Keine Bots, keine Orders, kein M19.183, keine Workflows, keine Archive.

* Erstes Buch je Modellempfang: Anfrage strikt nach dem Empfang (`request > rx`) und in derselben UTC-Minute.
* Gesperrt wird dieses Buch bei gleicher Anfragezeit (`same_time`), verspäteter Antwort außerhalb der Minute (`late`), veraltetem oder nach Antwort liegendem Börsenzeitstempel (`stale`, Toleranz 5 s vor der Anfrage) und ungültigem Buch (`invalid_book`).
* Nach der Auswahl gibt es keinen Ersatz durch ein späteres Buch. Fehlt ein Buch, lautet der Status `no_book`.
* Annahmen (Auftrag lässt sie offen): Toleranz 5 s und Buchgültigkeit (positive Level, monoton, Bid < Ask) sind hier festgelegt und noch nicht mit Christoph abgestimmt.

Lokal im Verzeichnis: `python3 -B -m unittest`.
