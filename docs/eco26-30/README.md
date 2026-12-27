# ECO26–30 · Offline-Orderbuch und Kapitalprüfung · 27.12.2026

**BLOCKED** für ALGO 240 und WLD. [Archivauftrag](https://github.com/Achi1984/meridian/issues/3031) und [ECO21–25](../eco21-25/README.md). Archivierte Betriebszeiten im Dezember dienen nur der Belegprüfung. Keine Regelentwicklung mit Daten nach 30.11.2026. Keine echten Marktverbindungen, Abonnements, Schlüssel, Zeitpläne oder Orders. M19.183 und alle Bots unverändert. 2027 gesperrt.

## ECO26 · Quellen

* [Historische L2-Daten von OKX](https://www.okx.com/de/historical-data) sind die erste Wahl zur Prüfung der damaligen Börsenstände. Ob für beide Swaps die erforderlichen Tage vollständig und kostenfrei verfügbar sind, ist offen. Die private Prüfliste enthält 44 UTC-Bezugspunkte an 14 Tagen. Keine historische Orderankunft ableiten. Je Instrument zusätzlich das letzte vorherige vollständige Buch, alle Änderungen, den nächsten Beleg und damalige Kontraktdaten verlangen.
* [OKX V5](https://www.okx.com/docs-v5/en/) beschreibt den öffentlichen Kanal books mit bis zu 400 Stufen und gebündelten Änderungen alle 100 ms. Keine Garantie für jedes Ereignis zwischen Aktualisierungen. books5, Bestpreise und einzelne REST-Abfragen erlauben Stichproben. Spot, andere Börsen, Kerzen und Markpreise ersetzen kein zeitgleiches Swap-Buch.
* [OKX-Änderungsprotokoll](https://www.okx.com/docs-v5/log_en/) zur Ablösung des checksum-Felds beachten. Die Prüflogik verknüpft prevSeqId mit seqId. Historische Datenschemata vor Import gesondert prüfen. Kein VIP-Kanal vorgesehen.

## ECO27 · Offline-Prototyp

recorder27.py verarbeitet ausschließlich vollständige synthetische Testsegmente vom 01.01.2000 UTC. Je Segment ein Instrument. Die Rohmeldung bleibt als Text mit lokaler Empfangszeit erhalten. Die Datei wird exklusiv angelegt, synchronisiert und gegen einen separaten Abschlussbeleg eingelesen. In der Demo liegen beide im gleichen Verzeichnis. Ein Angreifer mit Schreibzugriff auf beides könnte beides ersetzen. Eine externe unveränderliche Verwahrung, Schutz gegen Prozessabbruch und eine laufende Erfassung sind nicht implementiert.

Erste Nachricht snapshot, dann update. Sequenzsprünge mit passendem Vorgänger sind zulässig. Gleiche Sequenz nur bei leerer Bestätigung. Bei Reset, Lücke oder widersprüchlicher Zeit verwerfen und ein neues Segment mit vollständigem Buch verlangen. Das strenge Testformat lehnt auch unbekannte Löschungen und gekreuzte Bücher ab. verify30.py rekonstruiert unabhängig aus den Rohmeldungen und vergleicht Spitze und summierte Menge pro Seite. Keine Zertifizierung für Produktivdaten.

## ECO28 · Kosten und Abnahme

Für lineare Kontrakte mit Basiswert je Kontrakt erfordert assess belegte Tickgröße, Lotgröße, Menge, Kontraktwert und Gebühren. Vor realer Anwendung zusätzlich Gültigkeit, Mindestgröße, Währung, Typ, Multiplikator, Uhrabweichung und Marktphase prüfen. Die künstliche Frischegrenze von 500 ms ist kein Produktionsparameter. Entscheidung nur mit empfangenen Daten. Börsenbuch unmittelbar vor Ankunft mit späterem Folgebeleg. Bei zeitgleichem Update keine Reihenfolge unterstellen. Unzureichende Menge sperrt den vollständigen Durchschnittspreis. Der signierte Nachteil gegen den Entscheidungsmittelkurs enthält Spread, Bewegung und Tiefe. Gebühr nur einmal hinzurechnen. Keine Annahme über Warteschlange, echte Fills oder Maker-Rabatte. Für tatsächliche Kosten sind Abrechnungen, Gebührenwährung, Funding und vollständige Ausführungen nötig.

## ECO29 und 30 · Entscheidung

capital29.py prüft die beiden getrennten Konten aus festen Journalen. Nominal plus Einstiegsgebühr ist eine Barabdeckungsprobe. Die tatsächliche Margin hängt unter anderem von Kontomodus und Hebel ab und bleibt offen. Der Stresspuffer gilt nur für die abgeschlossene Stichprobe. Fixkosten und Steuern bleiben unbestätigt. Keine wirtschaftliche Freigabe. Die bisherigen Kriterien zu passivem Vergleich, Teilperioden, Versuchskorrektur und eingefrorener Vorwärtsmessung bleiben bestehen.

Claude soll die 44 Zeitbelege und die Kostenabgrenzung anhand eigener Rechnung prüfen. Copilot soll Sequenzbrüche, Manipulation, Teilmengen und Wiederherstellung unabhängig reproduzieren. Externe Abnahmen offen. Keine automatische Ausführung.

## Reproduktion

Python 3.11 oder neuer. Im Ordner end30 sind diese Tests ohne private Eingaben möglich.

```sh
sha256sum -c SHA256SUMS
python3 -B -m unittest -q
python3 -B -c "from audit30 import demo; print(demo('new_demo'))"
```

Die übrigen Prüfungen benötigen das private Paket mit den früheren Modulen und Eingaben. Immer ein neues, leeres Ziel verwenden. Die letzte Anweisung schreibt nur einen HTML-Bericht und nutzt ein temporäres Testverzeichnis.

```sh
python3 -B controls28.py > targets.json
python3 -B audit30.py new_segment > matrix.json
python3 -B report30.py > Bericht.html
```
