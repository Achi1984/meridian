# ECO36–40 · Zeitbelege und Funding · 27.12.2026

**BLOCKED**. Bestehende Buchungen werden offline überprüft. Kein Suchlauf nach neuen Signalen, keine Optimierung, keine Änderung an Bots oder M19.183, kein Zugriff auf 2027. Dezember nur als Betriebsnachweis. [ECO31–35](../eco31-35/README.md) und [Archivauftrag](https://github.com/Achi1984/meridian/issues/3031).

## ECO36

Acht protokollierte Aufrufe von ALGO 240 werden über die unverwechselbare GitHub-Run-ID mit der jeweiligen Ausgabe ALGO_240_PAPER verknüpft. Die Datei completion.json enthält Run-ID, Zeitpunkt, observed_until, mark und closed. Das Paket enthält die Codebelege als Text. Die unveränderten Signalbedingungen werden nur für die vier dokumentierten Einstiege nachvollzogen. Historische 15-Minuten-Kerzen mit Volumen in Kontrakten aus GET /api/v5/market/history-candles für ALGO-USDT-SWAP, bar=15m, limit=100, after jeweils 00:00 UTC am Tag im Dateinamen barsDD.json. Kontrolle von Hoch, Schluss und Volumen am letzten Signalbalken mit dem kompletten Trade-Tape. Die heute verfügbare Historie beweist keine frühere Publikationszeit.

## ECO37

[OKX-Handelsdateien](https://www.okx.com/historical-data). Originale in tape40 nach dem Muster https://static.okx.com/cdn/okex/traderecords/trades/daily/YYYYMMDD/INSTRUMENT-trades-YYYY-MM-DD.zip?v=1001 . Kalendergrenze UTC+8, abweichend vom UTC-Orderbuch. Vergleich des ersten Preises in der dokumentierten Exitkerze, der die bestehende Schwelle erreicht oder überschreitet, mit separater Implementierung. Der Zeitstopp benötigt keine Preisschwelle. Kein nachträgliches Verändern der Stoppreise. WLD Nr. 6 wird als weitere Zeitdiagnose zum gleichen späten Bezugszeitpunkt ausgewiesen, weil die Berührung nach dem Signal belegt ist. Keine Behauptung über eine Order, eine Stopausführung oder bereits vorhandene Position. Der zusätzliche Buchstand unmittelbar vor der Berührung ist nur Kontext, kein Füllpreis. Die 17er-Stichprobe aus ECO35 bleibt archiviert.

## ECO38

Nur drei ALGO-480-Journalabschlüsse. Das letzte Ausstiegsbuch vom 27.12. fehlt im öffentlichen Archiv beim Abruf (HTTP 404). Kein Ersatzpreis. Zwei verbleibende Gewinner bilden eine selektive Teilmenge. Keine Auswahl nach Gewinn. Beide Rechenwege vergleichen die fünf verfügbaren Seiten. Überschneidungen mit ALGO 240 nicht als unabhängige Evidenz zählen.

## ECO39 und ECO40

[OKX-Dokumentation](https://www.okx.com/docs-v5/en/). Realisierte Raten, Mark- und Handelskerzen nach funding39.py und fund40/marks.json. Zahlungsfenster nach Einstieg bis inklusive Ausstieg. ALGO-Journal anhand der Handelseröffnung, WLD anhand der Markeröffnung. Die neue Bezugsrechnung verwendet den Markpreis der jeweiligen Minute und abgerundete Kontrakte. Sie ist eine Näherung. Die tatsächliche Gebühr, historische Vertragsfassung und Abrechnung sind nicht belegt. Gebührenannahmen je Seite 7 bp ALGO bzw. 8 bp WLD. Stress verdoppelt Gebühren, Abweichung zur Buchmitte und negative Funding-Salden je Abschluss. Privatkosten und Steuern offen. Keine statistische Freigabe und keine externe Abnahme. Bestehende Hürden unverändert.

## Reproduktion

Python 3.11+, nur Standardbibliothek. Im entpackten privaten Paket in end40 arbeiten. SHA256SUMS für Quellcode, tape40.sha256 für die Zeitbelege, zusätzliche Hashbindungen im Code. Die Ergebnisse enthalten keine Anweisung zur Ausführung am Markt.

```sh
sha256sum -c SHA256SUMS
python3 -B -m unittest -q
python3 -B check40.py > result.json
cmp result.json ../findings40.json
python3 -B report40.py > Bericht.html
```

Der Bericht liest die gespeicherte findings40.json. Für separate Neuberechnung der Schnitte aus beiden bereits archivierten ECO35-Originalpaketen jeweils ein neues Verzeichnis wählen.

```sh
python3 -B algo480.py --build RAW NEW_ALGO
python3 -B buildtouch.py RAW NEW_WLD
```
