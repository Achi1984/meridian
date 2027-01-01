# QF151–180 · Gemeinsame Prüfung früher Ausstiege

Vorab #3869. Übernommen werden die Auswertungen und Tests aus #3413 (6f02630, Kalenderwochen), #3421 (21d5552, QF151–160), #3429 (cc1638f, QF161–170) und #3437 (3fe1c61, QF171–180). Die früheren Momentaufnahmen und eigenständigen Journalskripte bleiben in den Entwürfen. Die Integration verwendet die Journale des aktuellen QF131-Laufs und die Quellenprüfung #3792. Keine Handelsregel, keine Order und keine frühere Freigabe des Risikobudgets.

## Ablauf

Der bestehende GitHub-Bericht erzeugt mit --sync141 --qf180 im selben Prozess audit.json, sync141.json und qf180.json. Keine neuen Netzwerkabfragen. Ein PR prüft die Journale ohne Marktarchive. Nur auf main werden beim Paket-Push und im täglichen Lauf die archivierten Daten eingelesen. Für lokale Tests in jedem Verzeichnis qf131, qf141-sync, qf141, qf151, qf161, qf171 und qf180 jeweils python3 -B -m unittest ausführen.

* QF151–160 gleichen die Abdeckung mit QF131 ab. common trennt Lücken am Anfang, im Inneren und am Ende. Wochen beginnen Montag UTC. Das rollierende Fenster ab vorgestern kann keine vollständige Woche nachweisen. Wochenstabilität bleibt bei fehlenden Wochen oder Paaren offen. Überlappende Berichte nicht summieren.
* QF161–170 vergleichen für einen Kontrakt je Seite die regulären und ergänzten Bücher. timing misst die Verfügbarkeit ohne Quellenbindung. synchronization verlangt denselben Erfassungslauf wie die Warnung. ALGO 120/240 teilen sich ein Buch. Beide Kennzahlen betreffen die Datenqualität.
* QF171–180 prüfen nur die erste Warnung im Fenster je reservierter Position und die unveränderte ganze Kontraktzahl aus QF101. Jede Seite wird mit dem ersten strikten Buch nachgerechnet. Der tatsächliche Empfang muss in derselben UTC-Minute liegen. Die frühere Aufnahme muss vor dem späteren Journalempfang abgeschlossen sein. Ein Fehlalarm darf nur den belegten späteren Ausstieg derselben Position als Vergleich nutzen.
* In cases ist status das ursprüngliche Buchergebnis. Für effect ist zusätzlich sync=paired erforderlich. Bei Quellenabweichung, geteilter Liquidität, zu geringer Tiefe oder fehlender Uhr bleibt effect leer. no_budget und ungeklärte Warnungen stehen in selection. Es gibt keine Hochrechnung von Teilmengen.

## Interpretation

Alle Beträge in USDT vor Funding, mit Gebühren und volumengewichtetem Buchpreis. Differenz = früh minus spät. Die Zerlegung trennt vermiedene und zusätzliche Verluste von gesicherten und verpassten Gewinnen. Ergibt der frühe Ausstieg +3 USDT und der späte −2 USDT, sind 2 USDT Verlust vermieden und 3 USDT Gewinn gesichert. paired_only fasst nur anerkannte Vergleiche zusammen. Ohne Paar bleibt der Betrag unbekannt. portfolio_delta erfordert zusätzlich vollständige QF131-Abdeckung. Keine der Zahlen belegt eine tatsächliche Ausführung. Vorwärts ab 01.01.2027 UTC und technische Vorgeschichte getrennt. Keine Parameterwahl.
