# ECO31–35 · OKX L2 · 27.12.2026 · BLOCKED

Isolierte Prüfung bestehender Dezemberbuchungen, keine Strategievarianten und keine Entwicklung mit Dezemberdaten. Kein Lauf in Produktion. M19.183 und die 2027-Sperre bleiben unverändert. [Vorgänger](../eco26-30/README.md) und [Archivauftrag](https://github.com/Achi1984/meridian/issues/3031).

## ECO31 und 32 · Herkunft

[Historische OKX-Marktdaten](https://www.okx.com/historical-data), Tagesdateien SWAP mit 400 Stufen. Die öffentliche Downloadliste lieferte 15 passende Namen. Der 26.12. für ALGO fehlte in der Liste, war aber über den öffentlichen statischen Archivpfad im selben Namensschema abrufbar. Inhalt, Instrument, Datum und gzip-Integrität geprüft. Keine Anmeldung oder Bezahlung. [Instrumentdaten](https://www.okx.com/docs-v5/en/) per GET /api/v5/public/instruments für beide Swaps, Stand des Abrufs, keine historische Garantie.

Das private Manifest enthält die Adressen und lokalen SHA-256 aller 16 Originale. Originaldateien in zwei getrennten ZIPs. Das kompakte Prüfpaket enthält die unveränderten Datenzeilen ab letztem Snapshot bis zur ersten Meldung nach dem Bezugspunkt. SHA-256 belegt lokale Gleichheit, keine Signatur der Börse. Keine durchgehenden Sequenznummern in diesem Archivformat. Eine unbemerkte quellseitige Lücke ist nicht auszuschließen.

## ECO33 und 34 · Rekonstruktion

44 Seiten entsprechen 40 Instrument-Zeitpunkten. Vier zeitgleiche WLD-Paare. Ausstieg vor Einstieg, bereits verbrauchte Stufen abziehen. Letzter strikter Vorgänger, keine Interpolation. Folgebeleg nur zur Eingrenzung. Kontrollen für falsche Instrumente, Datum, Gleichzeitigkeit und fehlende Tiefe. 40 Geld- und Briefstände inklusive Mengen sowie 44 Seitenumsätze unabhängig ab Tagesarchiven nachgerechnet. Das belegt nur das Rechenergebnis an den Referenzzeiten. Die angezeigte Menge könnte vor Orderankunft entfallen.

ALGO nutzt protokollierte Aufrufzeiten. WLD nutzt Signalempfang und Empfang der vollständigen Ausstiegskerze. Kein tatsächlicher Orderzeitpunkt. WLD Nr. 6 bleibt wegen Stop im Einstiegsbalken ohne Ergebnis. Der Vergleich nutzt nur dieselben 17 Abschlüsse. Die möglichen Verzögerungen bei WLD-Stop und Ziel sind nicht aus der Buchmitte ableitbar.

Auf ganze Kontrakte abgerundete Journalmenge je Abschluss, 10 ALGO bzw. 1 WLD je Kontrakt. Gebührenannahme 7 bzw. 8 bp pro Seite und proportionaler Funding-Saldo aus dem Journal. Kein zusätzlicher pauschaler Preisabschlag. Der Stresstest belastet nochmals Gebühren, Preisnachteil zur Mitte und negative Funding-Salden. Diese lineare Sensitivität berücksichtigt keine zusätzliche Marktdynamik. Fixkosten, tatsächlicher Tarif, genaue Zahlungszeitpunkte, Steuer und Netto bleiben offen.

## ECO35 · Gegenprüfung

Die zwei Implementierungen gehen von den Rohmeldungen aus. Der unabhängige Weg setzt die Journalzeitpunkte ohne die ECO30-Liste neu zusammen. Archiv, Geld- und Briefkurse sowie Seitenumsätze werden im Kurzlauf gegen die gespeicherten Prüfergebnisse abgeglichen. Externe Abnahmen stehen aus. Keine automatische Freigabe. Frühere statistische Kriterien bleiben bestehen.

Python ab 3.11. Standardbibliothek, im Ordner end35. Nur die Unit-Tests sind ohne privates Paket verfügbar.

```sh
sha256sum -c SHA256SUMS
python3 -B -m unittest -q
python3 -B verify35.py
python3 -B analysis35.py > result.json
python3 -B report35.py legs.csv > report.html
```

Beide Original-ZIPs bei Bedarf in denselben Ordner RAW außerhalb des Codes entpacken. Vollständige separate Wiederholung mit unveränderten Dateinamen. Das neu komprimierte Archiv kann je nach gzip-Version andere Bytes haben. In diesem Fall dekomprimierte Datenzeilen vergleichen und ursprüngliche Pins unverändert lassen.

```sh
python3 -B extract35.py RAW new_segments
python3 -B independent35.py RAW > independent.json
python3 -B -c "from independent35 import walk; import json; print(json.dumps(walk('RAW'),sort_keys=True))" > walk.json
```

Zum Vergleich JSON-Objekte nach Schlüsseln prüfen. Das private Paket enthält l235/ind35.json und l235/walk35.json. Alle Zeitangaben UTC.
