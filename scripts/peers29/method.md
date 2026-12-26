# M18.29 · Korrelierte Vergleichsgruppen

Pro Einstiegstag D gilt der historische Umsatzkorb aus M18.28 mit seinem Informationsstand am Vortag T um 00 UTC. Der Zielkontrakt wird selbst ausgeschlossen. Für alle Vergleichsfenster wird eine einzige Liste der zehn stärksten positiven Pearson-Korrelationen gebildet. Bei Gleichstand entscheidet die alphabetische Reihenfolge. Die 60 täglichen einfachen Renditen enden an T−72h und schließen damit die drei letzten Tage der Messperiode aus. Je Paar müssen mindestens 30 gemeinsame Beobachtungen vorliegen. Symbolreihen, die später endeten, bleiben enthalten. Die Auswahl der Korbmitglieder nutzt den Informationsstand T, ist also keine rückdatierte Sektorliste von T−72h. Die Korrelation kann durch den gemeinsamen Gesamtmarkt entstehen.

Alle 15.278 IDs hatten mindestens 22 positiv korrelierte Kandidaten. peer ist das arithmetische Mittel der zehn einfachen Open-Renditen vom jeweiligen Zeitpunkt T−h bis T. Bei einem fehlenden Wert des Zehnerkorbs bleibt die Vergleichsrendite leer. Weder Ersatz durch schwächer korrelierte Coins noch Hochrechnung aus den vorhandenen Renditen.

| Zeitraum, Z positiv | Signale | Vollständig 1h | 4h | 12h | 24h | 72h |
|---|---:|---:|---:|---:|---:|---:|
| Dezember 2021 bis Ende 2024 | 3.780 | 2.844 | 2.844 | 2.844 | 3.780 | 3.780 |
| 2025 | 2.072 | 144 | 143 | 144 | 2.072 | 2.072 |
| 2026 bis 24. November | 1.529 | 64 | 64 | 65 | 1.529 | 1.529 |

Die kurzen Vergleichsfenster repräsentieren im späteren Zeitraum eine stark selektive Teilmenge. Die Stundenarchive konzentrieren sich auf umsatzstärkere Kontrakte. coverage.csv enthält die Anzahl vollständiger Paare nach Zeitabschnitt (2024 bezeichnet den Abschnitt bis einschließlich 2024), Z-Vorzeichen und Fenster für alle 15.278 Ereignisse.

Vor jedem Zugriff Datum Europe/Vienna prüfen. Ab 01.01.2027 ohne Auswertung abbrechen. Zur Reproduktion im isolierten historischen Arbeitsverzeichnis mit den ursprünglichen Beständen v44, market26, audited25 und den von feat29 erzeugten Renditematrizen zuerst python peers.py und dann python combine.py aus dem Verzeichnis peers29 ausführen. audit.csv enthält die zehn Nachbarn je ID und die kleinste ausgewählte Korrelation. data.csv enthält je ID fünf Zeilen mit id, h und peer. Beide Zwischendateien werden lokal erzeugt.
