# ECO11–15 · Ausführbarkeit am 27.12.2026

**BLOCKED** für alle fünf Modelle. [Vorprüfung](../eco06-10/README.md) und [Auftrag](https://github.com/Achi1984/meridian/issues/3031). Nur Dezember-Betriebsbelege. Keine Entwicklung mit Daten nach 30.11.2026, keine Strategievarianten, keine Änderungen an Bots oder M19.183, kein Zugriff auf 2027.

## ECO11 · Zeitbelege

18 ALGO-Einstiege mit Befehlszeit nach Ende des 15-Minuten-Balkens. Die geprüften Quellstände verwenden die Eröffnung bereits abgeschlossener Balken. Siehe [60](../../scripts/algo_lab/account.py), [120](../../scripts/reversal120/paper.py), [240](../../scripts/reversal240/paper.py) und [480](../../scripts/reversal480/runner480.py). Quellstand des Prüfbranches, keine Attestierung jeder historischen Laufversion. Weder der Zeitpunkt der Befehlszeile noch der Eröffnungspreis beweist eine Order. Bei WLD 18 verspätete Signalbelege gegenüber dem modellierten Einstieg, einer erst nach Ende des 30-Minuten-Balkens. Separat ein Stop im Einstiegsbalken bei unbekannter Ereignisfolge. Keine nachträgliche Preisersetzung. 0 von 36 vollständige Ausführungspaare.

## ECO12 · Spezifikation für einen getrennten Beleg je Handelsseite

Nur synthetische Tests in capture.py. Erforderlich wären je Vorgang eine unveränderliche Zuordnung von Signal, Instrument, Handelsplatz, Kontraktgröße, Richtung und Menge sowie UTC-Börsenzeit, Empfang, Entscheidung und tatsächlicher oder explizit hypothetischer Ankunft mit Uhrfehler. Bei überlappenden Zeitintervallen bleibt die Reihenfolge offen. Lückenlose Sequenz mit vollständigem Startbuch, Änderungen und Folgebeleg sichern. Rohdaten mit Prüfsumme getrennt verwahren. Entscheidung anhand lokal bekannter Daten vom Ankunftsbuch trennen. Kauf am Brief, Verkauf am Geld. Bei ungenügender Spitze bleibt der Gesamtpreis offen, bis tiefere Ebenen belegt sind. ECO08 prüft Tiefe separat. Kein Nachweis der Warteschlange oder eines tatsächlichen Fills. Kein Sammler, keine Aktivierung.

## ECO13 · Kosten

Netto je Abschluss gleich Brutto minus Gebühren minus separat gebuchtem Preisabschlag plus signiertem Funding. Stress zieht Gebühren, gebuchten Preisabschlag und die je Abschluss negative Fundingkomponente ein weiteres Mal ab. Innerhalb eines Abschlusses steht nur der Funding-Saldo zur Verfügung. 10.000 mal positiver Rest geteilt durch den gesamten Ein- und Ausstiegsumsatz ergibt den gleichmäßigen zusätzlichen Spielraum in Basispunkten. Fixe Mengen und Umsätze. Null bei Defizit. Keine Prognose oder vollständige Kostenverdopplung bei unbekannter Ausführung. Brokerkosten, Steuern, KI und Aufwand bleiben unbestätigt.

## ECO14 · Brutto statt Saldierung

Alle sieben offenen Positionen der 25 zentralen Konten gegen fünf Git-Blob-IDs und Kontostände abgeglichen. 2.496,39 USDT Einstiegsnominal, 2.548,25 USDT absoluter Marktbetrag aus zeitversetzten Meldungen. H zweimal als Short. Keine Addition mit dem früheren Fokus-Höchststand von 4.100 USDT. Für 40 weitere Vergleichszeilen fehlen einheitliche Zeitreihen. Gemeinsame Margin und Gesamtspitze unbekannt.

## ECO15 · Prüfentscheidung

Zwei lokale Rechnungen ab Journalen, darunter verify.py mit Dezimalrechnung. Freigabe bleibt auch bei positivem Stress gesperrt. Unabhängige externe Abnahme ausstehend. Claude soll Zeitkausalität und Funding je Abschluss ab Rohjournal widerlegen. Copilot soll Sequenzfehler, unzureichende Tiefe, Überlappung und Mehrfachrisiko mit eigenem Code prüfen. Keine externen Läufe gestartet. Vorab definierte passive Messlatte bei gleichem Risiko, doppelte Kosten, getrennte Zeiträume, Versuchskorrektur und eingefrorener Vorwärtstest bleiben zwingend. Allein Christoph entscheidet über Freigaben.

Python 3.11+, nur Standardbibliothek. Im privaten Paket aus last ausführen. Für eine lokale Kopie aus GitHub entsprechen src und next den Verzeichnissen eco01-05 und eco06-10. Die privaten Ordner input und states gehören nicht auf GitHub. Ohne diese sind nur die synthetischen Tests möglich.

```sh
sha256sum -c SHA256SUMS
python3 -B -m unittest -q
python3 -B verify.py ../input
python3 -B review.py > result.json
python3 -B brief.py > Bericht.html
```
