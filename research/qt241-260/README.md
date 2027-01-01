# QT241–260 · Speicherbedarf für die Forschung

[Vorabauftrag #3547](https://github.com/Achi1984/meridian/issues/3547) · [QT241–255 Messwerte, Bedienung und Grenzen](storage.md)

**Entscheidung** · Geschlossene Segmente lassen sich offline verlustfrei verkleinern. Wir behalten die laufende Studie und ihre ursprüngliche Aufzeichnung getrennt. Kein Deployment, keine automatische Löschung, keine Lizenzkosten. Bei paralleler Aufbewahrung beider Formate ergibt das kurze Beispiel rund 18 GB in 90 Tagen vor Sicherung und SQLite. Für eine belastbare Dimensionierung fehlen Lastspitzen und volle Handelstage.

## QT256–258 · Archivbestand und Planung

Im Paketverzeichnis mit Python 3.11+ unter Linux. Für Gepacktes Dateinamen mit gleicher Breite und UTC-Zeit verwenden, je Ordner ein abgeschlossener Zeitraum. Beispiel für ein separates unveränderliches Tagesverzeichnis.

```sh
python budget.py seal /data/archiv/20270101 /data/20270101.json
python budget.py verify /data/archiv/20270101 /data/20270101.json
```

Die Bestandsliste außerhalb des Archivs sichern. Jeder Lauf liest alle bz2-Segmente vollständig, prüft Ende und Zeitfolge, zählt Dateilücken über fünf Sekunden und ermittelt den Platz bei einfacher sowie doppelter Datenrate. Die Liste erkennt nach ihrer Erstellung verlorene oder zusätzliche Dateien. Eine bereits vorher fehlende Datei ist damit nicht sicher erkennbar. Keine automatische Nachfüllung. Prüfung am kurzen Original mit Erstellen, erneutem Vergleich und absichtlich überlappender Kopie. Letztere wurde zurückgewiesen.

## QT259–260 · Einordnung der elf Projekte aus dem Beitrag

Die Umsetzung übernimmt Prinzipien ohne Fremdcode oder weitere Laufzeitdienste. Die Links führen zu den Projektquellen.

| Werkzeug | Entscheidung für Meridian |
|---|---|
| [Point72 CSP](https://github.com/Point72/csp) | Gleicher Ereignisprozessor für Empfang und Wiedergabe. Vergleich vollständiger Ergebniszeilen per Prüfsumme. |
| [Two Sigma Flint](https://github.com/twosigma/flint) | Zeitreihen strikt nach Verfügbarkeit ausrichten. BTC61–70 verlangt für jedes getestete Zeitfenster alle Markpreisminuten. Kein Spark-Cluster. |
| [Bloomberg Memray](https://github.com/bloomberg/memray) | Speicherverbrauch messen. Zunächst Linux-Prozessspitze im Benchmark, bei auffälligem Wachstum wäre eine Aufschlüsselung nach Speicherzuweisung sinnvoll. |
| [Jane Street magic-trace](https://github.com/janestreet/magic-trace) | Verarbeitung separat von Netzzeit messen. Lokales p99 ist keine Börsenlatenz. |
| [Goldman Sachs gs-quant](https://github.com/goldmansachs/gs-quant) | Getrennte Kostenszenarien und gleiches Nominal in BTC61–70. Keine proprietären Daten eingebunden. |
| [ArcticDB](https://github.com/man-group/ArcticDB) | Versionierte Datenstände als Prinzip über Manifest und Inhaltsprüfsummen. Kein Datenbankwechsel. |
| [JPMorgan Python Training](https://github.com/jpmorganchase/python-training) | Lehrmaterial für Analysten und Trader. Kein überprüfter Signalgeber. |
| [Perspective](https://github.com/perspective-dev/perspective) | Für spätere Visualisierung geeignet. Keine Dashboardarbeit. |
| [D-Tale](https://github.com/man-group/dtale) | Explorative Sichtung erst außerhalb geschützter Testperioden. Kein Webserver. |
| [TernFS](https://github.com/XTXMarkets/ternfs) | Verteiltes Dateisystem für deutlich größere Datenmengen. |
| [Hardcaml](https://github.com/janestreet/hardcaml) | Hardwareentwurf ohne belegten Bedarf im Projekt. |

Der Beitrag gibt brauchbare Hinweise für reproduzierbare Messungen. Die vorgeschlagene Suche unter tausend Varianten würde die Zahl der Auswahlversuche erhöhen. Hier bleibt es beim festgelegten Filter und allen vorab genannten Hebeln.
