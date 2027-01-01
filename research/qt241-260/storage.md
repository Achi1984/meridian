# QT241–255 · Weniger Speicher für die OKX-Aufzeichnung

**Ergebnis vom 1. Januar 2027** · 3.100 Nachrichten über 209,099 Sekunden zwischen erstem und letztem Empfang. Die beiden vollständigen Minutenpaare ergaben nach dem Entpacken genau dieselben Analysezeilen. Keine Aussage über Rendite oder langfristige Datenraten.

| Archiv | Bytes | Hochrechnung auf 90 Tage |
|---|---:|---:|
| Unveränderter kurzer Originalmitschnitt | 238.963 | 8,89 GB |
| Dieselben Ereignisse im Format des QT221-Sammlers, kompaktes JSON und gzip Stufe 2 | 323.450 | 12,03 GB |
| QT241 mit bzip2 Stufe 9 und Abschlusszeile | 161.008 | 5,99 GB |

QT241 spart gegenüber dem nachgebildeten Sammlerformat 50,22 % und gegenüber der ursprünglichen Testdatei 32,62 %. Die ältere Schätzung von 8,6 GB verwendete 215 Sekunden Gesamtlaufzeit. Alle Werte hier beruhen auf der kürzeren Zeitspanne zwischen den Empfangsstempeln. Eine einzelne ruhige oder aktive Phase kann den Bedarf stark verzerren. Die Zahlen gelten für eine einzige Archivkopie ohne SQLite, Sicherung und Platzbedarf während der Umwandlung. Der Prototyp behält das Original und **erhöht** dadurch zunächst den Platzbedarf. Kein Dienst wurde geändert.

## Umfang und Grenzen

- QT241–245 · Abgeschlossene gzip-Segmente zeilenweise lesen, Größe auf 1 MiB pro Nachricht begrenzen, Empfangszeit und Reihenfolge prüfen, Originalbytes einschließlich aller Nachkommastellen erhalten und blockweise komprimieren.
- QT246–250 · Anzahl und SHA-256 der unkomprimierten Zeilen als Abschluss speichern, erneut lesen, gegen den Eingangsprüfwert vergleichen, Ausgabe ohne Überschreiben veröffentlichen und Quelle erhalten. Das erkennt beschädigte Inhalte und fehlende Zeilen innerhalb der Datei. Vollständig fehlende Dateien und absichtliches Neuschreiben mit neuer Prüfsumme erfordern eine unabhängige Bestandsliste. Nur vollständig gelesene Archive gelten als geprüft.
- QT251–255 · Original und Archiv durch dieselbe Engine aus QT221 schicken, Anzahl und Prüfsumme aller Ergebniszeilen vergleichen, lokale Verarbeitungszeit und Speicher messen und eine getrennte öffentliche Kurzaufnahme ermöglichen. Ein Replay umfasst eine ununterbrochene Verbindung vom Snapshot an. Stundenabschnitte derselben Sitzung gemeinsam in Empfangsreihenfolge angeben. Nach einem Verbindungsabbruch eine neue Sitzung beginnen. Fehlerhafte Sequenzen brechen die Auswertung ab.

Der [Messlauf](storage.json) beanspruchte für Packen und Verifizieren 316 ms, für das Replay 174 ms. 99 % der einzelnen Engine-Aufrufe lagen bei höchstens 110,12 µs, ohne Netz, Dekodierung oder Orderversand. Spitzenwert des gesamten Python-Prozesses unter Linux rund 24,7 MiB. Nur der kurze Benchmark speichert pro Nachricht einen Messwert. Die Kompression läuft außerhalb der zeitkritischen Datenerfassung.

## Reproduktion unter Linux

Im Paketverzeichnis mit Python 3.12 ausführen. Für das Packen genügt die Standardbibliothek. Replay, Tests und Kurzaufnahme importieren QT221–240 und dessen websockets-Abhängigkeit. Das Zielverzeichnis muss lokale Hardlinks unterstützen. Keine Zugangsdaten erforderlich.

```sh
python -m venv /tmp/qt241-venv
. /tmp/qt241-venv/bin/activate
python -m pip install websockets==16.0
export PYTHONPATH=../qt221-240
python -m unittest test_compact
python compact.py smoke /tmp/qt241-neu
python benchmark.py /tmp/qt241-neu/capture.gz
python compact.py pack /tmp/qt241-neu/capture.gz /tmp/qt241-kopie.bz2
python compact.py replay /tmp/qt241-kopie.bz2
```

Der optionale Kurzlauf endet nach ungefähr 215 Sekunden und benötigt ein neues Verzeichnis. Ein neuer Mitschnitt liefert andere Zahlen. Die ursprüngliche Rohdatei bleibt außerhalb von Git. Weder ein neuer Dauerbetrieb noch eine Änderung der vorab festgelegten Studie ist Bestandteil dieses Tests.
