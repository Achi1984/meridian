# ECO41–45 · Offline-Prüfung vom 27.12.2026

Keine Freigabe. Dezember dient ausschließlich der Betriebsdiagnose vorhandener Paper-Ereignisse. Entwicklungsgrenze bleibt 30.11.2026. Keine Anbindung, kein Auftrag, keine Aktivierung. M19.183 und die Sperre 2027 bleiben unverändert.

## Reproduktion

Python 3.11+ mit Standardbibliothek im Verzeichnis end45 des privaten Prüfpakets. Auf GitHub heißt das Verzeichnis docs/eco41-45 und enthält nur Code und Dokumentation.

    sha256sum -c SHA256SUMS
    python -B -m unittest -q
    python -B matrix45.py > /tmp/eco45-replay.json
    cmp /tmp/eco45-replay.json ../matrix45.json
    python -B report45.py > /tmp/eco45.html

Für die separate Rohdatenprüfung die früheren beiden OKX-L2-Archivteile außerhalb des Prüfpakets entpacken. RAW bezeichnet das Verzeichnis mit den Tagesdateien. In einem leeren separaten Zielverzeichnis die Ausschnitte neu erzeugen.

    python -B independent42.py "$RAW" > /tmp/wld42.json
    cmp /tmp/wld42.json ../l245/ind42.json
    python -B slices45.py "$RAW" /tmp/eco45-slices
    cmp /tmp/eco45-slices/manifest.json ../l245/manifest.json

## Grenzen und Abnahme

* ECO41 prüft ausschließlich künstliche Zeitketten. Lokale Sequenznummern und Fristen sind Testwerte. Für reale Nachweise fehlen synchronisierte Empfangs-, Entscheidungs-, Ankunfts- und vollständige Ausführungsbelege. Der Vergleich vor Aufruf und nach Ergebnis misst nur zwei Buchstände.
* ECO42 verwendet das erste Handelsereignis an oder jenseits der bestehenden Stoppschwelle. Alle Buchmeldungen des ersten strikt späteren Zeitstempels werden verarbeitet. Der spätere Vergleich stammt aus ECO35 vor Kerzenempfang. Gleiche Seite und Kontraktzahl, positive Differenz bedeutet Nachteil des späteren Buchs vor Gebühren. Sichtbare Tiefe belegt keine Ausführung.
* ECO43 hält die zwei fehlgeschlagenen Archivantworten und den leeren Katalogauszug fest. Die fehlende ALGO-480-Seite bleibt unbekannt. Keine Ersatzkurse.
* ECO44 prüft nur das Vorzeichen gepaarter Nettoüberschüsse gegen einen vorher fixierten passiven Vergleich bei gleichem Risiko. Unabhängige Intervalle mit konstanter Erfolgswahrscheinlichkeit, Gleichstand als Misserfolg. Einseitig, Bonferroni 0,05/K, mindestens 80 Prozent Teststärke, n ab 50. Keine Aussage über Gewinnhöhe. K ist offen. Die übrigen Hürden bleiben bestehen.
* ECO45 bleibt gesperrt. Externe Prüfer müssen ab Rohdaten separat nachrechnen. Die zweite interne Implementierung deckt WLD-Berührung und erstes Folgebuch ab. Sie ersetzt keine externe Abnahme.
