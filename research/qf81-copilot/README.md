# QF88–89: synthetische Zeitprüfung

Offline-Referenz und Unittests: `python3 -m unittest discover -s research/qf81-copilot -p 'test_*.py'`.
Keine Netzwerkzugriffe, Konten, Orders oder Marktdaten. Minutenmarke,
Marktzeit, Paperdatenstand, Paperpublikation und eigene Modellbeobachtung bleiben
getrennt. Das Paperalter wird anhand des Datenstands gegenüber der
Modellbeobachtung geprüft; fünf Minuten sind einschließlich. Eine neue
Publikation ersetzt keinen alten Datenstand. Zusätzlich prüft ein Test die
bestehende QF71-Quellprüfung.

Die synthetischen 120- und 240-Minuten-Prüfpunkte stehen für ALGO-Haltedauern,
30 Minuten für eine WLD-Kerze, nicht für deren Haltedauer. Ein Zeitnachweis
verlangt eine lückenlose Minutenfolge bis einschließlich Prüfpunkt, eine
gesondert vorliegende Kerze mit Schluss am Prüfpunkt, einen innerhalb seiner
Minute beobachteten Markt und Modellstand sowie eine
Bestätigung frühestens am Prüfpunkt. Eine Entscheidung darf weder der
Bestätigung noch der eigenen Beobachtung vorausgehen. Eine spätere Bestätigung
wird nicht zurückdatiert; fällt sie außerhalb der Prüfminute, ist für diese
Minute kein Nachweis vorhanden. Fehlende Minuten werden nicht ergänzt.

Dies ist eine konservative synthetische Prüfreferenz, keine Handelsregel und
kein Nachweis tatsächlicher Fills oder Datenqualität. Sie vergleicht noch nicht
die separate QF81-Implementierung, die auf diesem Quellstand nicht vorliegt.
