# QT186–190 · Welche Preise waren sichtbar?

**QT186 · Auswahl.** Die [45 geprüften bookTicker-Tagesadressen 2026](../qt161-180/depth_sources.csv) lieferten bei QT166–170 jeweils HTTP 404. Für die zusätzliche Prüfung wurde wegen verfügbarer Daten der erste Monat der historischen BTC21–30-Kontrolle gewählt. Januar 2024 enthält acht freigegebene ALGO-120-Geschäfte. Alle acht bleiben in der Liste. Kein Rückschluss auf Ausführungen 2026.

**QT187 · Zeitpunkt.** [Signale und Minutenpreise](quotes_schedule.csv) aus [BTC21–30](https://github.com/Achi1984/meridian/pull/3524), ALGO 120, Filter aufwärts, 1 Minute Verzögerung, Januar 2024. Verkauf 120 Minuten nach dem Kauf. [Sechs Tagesarchive](quotes_manifest.txt) von [Binance USD-M](https://data.binance.vision/?prefix=data/futures/um/daily/bookTicker/ALGOUSDT/) über die offiziellen CHECKSUM-Dateien verifiziert. Die [16 historischen Quotes](quotes_book.csv) sind die letzten vor dem Modelltermin, gemessen an event_time und mit transaction_time ebenfalls strikt davor. Bei gleicher Veröffentlichungszeit entscheidet zuletzt die Update-ID nach Transaktionszeit. Medianalter 258 ms, Spannweite 9 bis 1.272 ms. Der Median des Spreads relativ zur Mitte ist 5,04 Basispunkte. Transport zum Empfänger und spätere Ausführung bleiben offen.

**QT188 · Mengen.** Modellkauf von 1.000 USDT vor Gebühren zum Briefkurs, Verkauf derselben rechnerischen Menge zum Geldkurs. Keine Losrundung in diesem Vergleich. Bei sieben Geschäften reichte die angezeigte Menge auf beiden Seiten. Am 3. Januar um 13:16 UTC standen 1.857,6 ALGO zum besten Briefkurs für einen gewünschten Kauf von rund 4.871 ALGO bereit. Der Restpreis ist unbekannt. Das betroffene Geschäft war im Minutenmodell negativ. Das Weglassen verzerrt die Rendite nach oben, daher nur ein paarweiser Vergleich auf den sieben vollständigen Datensätzen. Keine echten Fills.

**QT189 · [Gegenrechnung](quotes_pairs.csv).** Summe der Einzelergebnisse ohne Wiederanlage bei festem Nominalbetrag. Funding je Einheit aus dem BTC30-Minutenmodell rückgerechnet, gegen beide Kostensätze geprüft. Der Zuschlag von 7 bzw. 14 Basispunkten je Seite wird auch auf die beobachteten Kurse aufgeschlagen. Da die Modellkosten Schlupf enthalten, kann dabei ein Teil der Ausführungskosten doppelt angesetzt sein.

| Sieben gemeinsame Geschäfte | Minuten-Open | Geld und Brief | Differenz |
|---|---:|---:|---:|
| 7 bp je Seite | +31,40 USDT | +28,42 USDT | −2,98 USDT |
| 14 bp je Seite | +21,57 USDT | +18,60 USDT | −2,98 USDT |

**QT190 · [Separate OKX-Tiefenprobe](quotes_okx.csv).** Zwei [TS81-Bücher](quotes_samples.json) vom 1. Januar 2027 ohne Signal. Kauf über die sichtbaren Briefstufen und sofortiger Rückverkauf über die Geldstufen desselben Buchs. Höchstens 1.000 USDT einschließlich Kaufkosten und ausschließlich ganze Kontrakte zu zehn ALGO. Bei 7 bp je Seite betrugen die Kosten der simulierten Rundreise 2,03 bzw. 2,41 USDT. Das ist eine statische Liquiditätsprobe. Zwischenzeitliche Preisbewegungen, Konkurrenz und eigene Marktbeeinflussung sind nicht abgebildet.

In research/qt181-200 mit Python, pandas und curl `python quotes.py` ausführen. Die sechs Archive werden lokal in quotes_data/ zwischengespeichert und gegen das Manifest geprüft. `python -m unittest test_quotes` führt vier Tests mit den hinterlegten Ergebnissen aus.
