# M15.11–15 · Gleiche Listingtage und Kursweg

**Entscheidung M15.15 — kein neuer Vorwärtstest.** Das Aussortieren gestiegener oder unveränderter Kurse erhöht das simulierte Netto in der Hauptgruppe um 68,17 USDT. Das Unsicherheitsintervall enthält null, die kleinere bestätigte Gruppe verliert und der kombinierte Stress bleibt negativ. Keine Änderung an Bots oder Tests. 2027 ist reserviert.

[Vorabplan #2471](https://github.com/Achi1984/meridian/issues/2471) · [Claude #2472](https://github.com/Achi1984/meridian/issues/2472) · [Archivlauf](https://github.com/Achi1984/meridian/actions/runs/51665056154) · [Zusammenfassung](summary.csv) · [147 Kontoläufe](results.csv)

## M15.11 · Gleicher UTC-Kalendertag

Von 549 Binance-Terminen sind 236 im früheren Börsenabgleich enthalten. 72 Kontrakte beginnen am selben UTC-Tag, 65 haben einen verwendbaren OKX-Buchnachweis. Das sagt nichts über sekundengleiche Erstnotierung aus. Für 17 dieser 65 Fälle liegt zusätzlich ein bestätigter OKX-Start aus dem früheren Audit vor. Die damalige Prüfung war auf neutrale BTC-Phasen an Tag 7 konzentriert. Diese Teilgruppe ist keine Zufallsstichprobe. Die übrigen 100 buchgeprüften Fälle mit abweichenden Starttagen erzielen im eigenen Konto +80,78 USDT gegenüber +356,47 bei gleichem Tag. Unterschiedliche Märkte und Zeiträume verhindern eine kausale Zuordnung.

## M15.12 · Bevorzugte Hypothese

Short zum Binance-Tag 30 über das historische OKX-Buch nur, wenn der Binance-Eröffnungskurs an Tag 29 unter dem an Tag 1 liegt. Tag 0 ist der erste archivierte Handelstag. Der Filter kennt weder den Einstiegskurs noch den späteren Verlauf. Kein Hebel oder Reinvestieren. Je Konto 5.000 USDT, vier Plätze mit 250 USDT, 120 Stunden, Nettostopp 10 %, Finanzierung und Kosten aus [M15.07](../m1510/README.md).

| [Hauptgruppe](same.csv) | Trades | Netto USDT | Max. Rückgang | 2× Kosten | Ohne 2025 | Ohne fünf Wochen | Stress+ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Alle |65|356,47|4,42 %|343,87|104,78|−106,88|−250,18|
| D29 unter D1 |47|424,64|3,80 %|414,62|206,95|−29,11|−100,34|
| Übrige |18|−68,17|2,45 %|−70,75|−102,17|−249,73|−184,58|
| Sinkender Käuferanteil |41|174,92|3,70 %|167,28|125,17|−208,10|−222,99|
| Dreifachbedingung |3|−44,11|1,90 %|−44,58|−49,87|−49,87|−52,75|

Für den Kursfilter entfallen auf die Zeit bis Ende 2024 +54,63, auf 2025 +217,68 und bis November 2026 +152,32 USDT. 2026 sind es nur sechs Trades. Ohne den besten Einzelkontrakt ZAMA bleiben +327,15. Die fünf besten Wochen zusammen tragen +453,75 bei. Ausstieg nach 120 Stunden oder Stoppauslösung, Wochen nach Eintritt ab Montag UTC. Stress+ schließt Einstiege 2025 aus, verwendet 14 statt 7 Basispunkte je Seite, zusätzlich 50 Basispunkte auf Stoppkäufe und entfernt die fünf besten verbleibenden positiven Wochen ohne Nachbelegung. Ohne den zusätzlichen Stoppaufschlag bleiben −89,35.

## M15.13 · Absolute Startabstände

| Abstand | Trades | Netto USDT |
|---|---:|---:|
| 0 Tage |65|356,47|
| 1 Tag |26|−118,08|
| 2–3 Tage |13|−13,54|
| 4–7 Tage |15|67,64|
| 8–14 Tage |16|−29,36|
| Ab 15 Tagen |30|174,13|

Kumulativ bis 1, 3, 7 und 14 Tage sind es +238,39 / +224,85 / +292,49 / +263,13 USDT in eigenen Konten. Kein gleichmäßiger Verlauf. Die Gruppen überlappen sich. In features.csv ist lag das OKX-Alter minus 30 am Binance-Signaltag, positiv bei früherem OKX-Start.

## M15.14 · Kaufdruck

[Alle Merkmale](features.csv) und [mediane Kursabschnitte](paths.csv). Käuferanteil ist der von aggressiven Käufern ausgelöste USDT-Umsatz geteilt durch den gesamten USDT-Umsatz je Siebentagesfenster. D22–28 wird mit D15–21 verglichen. Kein fehlender Anteil. Die Dreifachbedingung verlangt zusätzlich mindestens 20 % Anstieg von D1 bis D7 und einen Rückgang von D21 bis D29. Sie misst keinen fundamentalen Wert. Drei Treffer erlauben kein belastbares Urteil.

## M15.15 · Gegenprüfungen

- [Bestätigte Teilgruppe](verified.csv) mit dem Filter −13,19 bei 13 Trades gegenüber +52,65 bei 17. Somit stammt der Vorteil im Gesamtsample aus der übrigen Gruppe.
- [Andere Binance-Symbole](external.csv) außerhalb der 236 gemeinsamen Kandidaten. Aus 313 Terminen entstehen ohne Kursfilter 305 Trades mit +941,32 USDT, mit Filter 236 Trades mit +544,46. Ausführung zum Binance-Open. Diese Gegenprobe untersucht das Kursmerkmal, nicht gleiche Listingtage. Auch diese Historie wurde schon analysiert.
- [Gepaarter Vergleich](paired.csv) des mittleren wöchentlichen Unterschieds in 262 Kalenderwochen einschließlich Leer- und Randwochen. 5.000 zirkuläre Blockstichproben zu vier Wochen, Seed 1515. Hauptvergleich +0,26 USDT je Woche, 95-%-Perzentilintervall −0,83 bis +1,27. Die Wochen werden gemeinsam gezogen. Keine erneute Portfolioauswahl innerhalb der Ziehungen. Keine Aussage über die Gleichwertigkeit der Regeln.

Die historischen Rückgänge beruhen auf Stundenkursen. Buchdaten belegen keine reale Ausführung. Fehlende Bücher, Finanzierung mit Preisnäherung, fehlende historische Lotgrößen und das nachträglich gewählte Universum begrenzen die Übertragbarkeit. Keine zeitlich unabhängige Bestätigung.

## Reproduktion

Python 3.11+, pandas und numpy im Ordner scripts/m1515. Die Tests der gespeicherten Tabellen benötigen keine Roharchive. EXTRA, LATE, HOUR und NEW wie bei M15.10. EXTRA enthält zusätzlich days0.csv bis days7.csv. Für FLOW fetch15.py mit Argument 0 bis 7 neben jobs.csv ausführen und flow0.jsonl bis flow7.jsonl gegen archive.sha256 prüfen. Die 7.686 Tagesumsätze werden mit dem vorhandenen Archiv verglichen.

    python study.py EXTRA LATE HOUR NEW FLOW
    python audit15.py NEW
    python -m unittest discover

Die Claude-Funktion prüft alle 549 Signalzuordnungen. audit15.py berechnet die 65 Ein- und Ausstiege samt Funding direkt aus den Archiven erneut. Drei Szenarien der bestätigten Gegenrichtung ohne 2025 sind leer und wurden ausgelassen.
