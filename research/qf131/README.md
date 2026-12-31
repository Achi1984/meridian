# QF131–140 · Datenabdeckung und gemeinsames Portfolio

Vorab in #3396 festgelegt. Lesende Auswertung der drei bestehenden Arme ALGO 120/240 und WLD. Keine neue Strategie, keine Optimierung, kein Eingriff in Konten.

## Daten

* QF131 und QF132 zählen je Arm UTC-Minuten, fehlende Zeilen, ausdrückliche Lücken und längste zusammenhängende Lücke einschließlich der Ränder. QF91 wählt bei Überlappungen die zuerst gestartete Probe. duplicates zählt zusätzliche Zeilen für alle Arme gemeinsam.
* QF133 und QF134 prüfen nach jedem gültigen Modellempfang das erste Buch in derselben Minute und getrennt bis 60 Sekunden. Zwei Seiten für je einen Kontrakt dienen der Prüfung der Datenqualität. Die letzte unvollständige Diagnose wird ausgeschlossen. Ein ungültiges erstes Buch bleibt ungültig. Dies belegt keine Ausführbarkeit der vollen Größe.
* QF140 startet täglich um 08.43 UTC. audit.json bleibt 30 Tage verfügbar. portfolio enthält vorgestern UTC bis zur letzten vollen Minute, closed_days nur abgeschlossene UTC-Tage mit mindestens zwei Stunden Nachlauf für verspätete Archive. Der Bericht liest planmäßige QF81- und QF71-Erstläufe erneut ein. Laufende Uploads können Randlücken verursachen. Die Datumstrennung zum 01.01.2027 UTC folgt der Warnkerze. Berichte, Zeitfenster und überlappende Abschnitte nie addieren.

## Vergleich

* QF135 und QF136 halten die erste vorläufige Warnung innerhalb des Berichts je Arm und Positionsbeginn fest, auch bei Fehlalarm oder fehlendem Preis. Unklare Identität sperrt die betroffenen Kandidaten. Ein früheres Signal außerhalb des Fensters ist unbekannt. Die Auswahl gilt über beide Phasen hinweg. QF121 prüft Position und Journal. Dessen ursprüngliche Zähler paired vor der Auswahl dienen nur der Diagnostik.
* QF137 übernimmt die QF101-Reservierungen inklusive Verzögerung bis zur Journalmeldung und gemeinsamer ALGO-Belegung. Keine frühere Risikofreigabe, keine Wiederanlage, identische ganze Kontrakte. budget beschreibt die gesamte fixierte Journalhistorie zum Abruf. Positionen ohne Budget werden ausgeschlossen. Nicht ausführbare Größen bleiben sichtbar.
* QF138 ermittelt in USDT die Differenz früher minus später einschließlich Gebühren und Buchwirkung nach QF111, vor Funding. Primär gilt der strikte Journalvergleich. Die 60-Sekunden-Diagnose und 15/30/60 Minuten sind getrennte Gegenrechnungen. Bei einem Fehlalarm ist die Journalreferenz der spätere Ausstieg derselben Position. Positiv bedeutet einen Vorteil für den früheren Ausstieg. Ohne Warnung bleibt die Position in beiden Varianten gleich.
* QF139 weist paired_delta nur für vorhandene Paare aus. portfolio_delta bleibt bei Modelllücken in einem Arm, ungeklärten Ausstiegen, fehlenden Paaren oder leerer Stichprobe null im JSON-Sinn. Eine vollständig erfasste Differenz betrifft nur das Beobachtungsfenster. Sie ist weder eine Rendite noch ein Beleg realer Ausführungen. Fehlende Daten werden nicht aufgefüllt.

Lokal im Verzeichnis `python3 -B -m unittest`. Der PR prüft zusätzlich die öffentlichen Journale ohne Archive. Nur Zeitplan und Paket-Push auf main nutzen `portfolio131.py --archive` mit lesendem GitHub-Zugriff.
