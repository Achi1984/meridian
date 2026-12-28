# Meridian · ECO151–155 · 28.12.2026

**Keine Freigabe.** Betriebsdiagnose bestehender Paperfälle. Keine Varianten oder Parameterwahl aus Dezember. Entwicklungsstichtag 30.11.2026, M19.183 eingefroren und 2027 gesperrt. Kein Hintergrundlauf. Externe Abnahmen offen.

## ECO151 · ALGO

v12-algo-240/state.json Blob 96eec59f870e35aa7b4a1f070e39c35130976b25. 13:15 Wien. Gegenüber b9cf035d3fbfcf36a8d2b63b8062ebbe08100a03 nur state.json geändert. Die abgeleitete Ereignisliste ist leer. Vier Abschlüsse +46,21 USDT, mit offener Bewertung +54,00. Modellzeit 14:15, vollständige Kerze nach Puffer frühestens 14:31:30. Ausstieg, Funding und Ausführbarkeit bleiben offen. Nach tatsächlicher Buchung den ersten Folgestand und die Ereignisliste über end140/receipt.py gesondert prüfen.

Die zusätzliche Buchung auf v12-algo-120 in events/52287564082-1.json seit 51f2e9e7bff42274682f7154742d27b66100a16a ergibt +11,815467 USDT. Gleicher Einstieg um 10:15, anderer Ausstieg um 12:15. Separat gegen Gebühren und Kontostand geprüft.

## ECO152 · Vor und nach den Einstiegen

OKX USDT-Swaps. 15-Minuten-Kerzen. Quelle https://www.okx.com/api/v5/market/history-candles mit instId COIN-USDT-SWAP, bar 15m und den Paaren after/limit 1798009200000/64 sowie 1797979500000/98. Rohantworten und Prüfsummen im privaten Paket. Kerzenöffnungen belegen Modellpreise. Echte Füllungen und Signalempfang sind damit nicht nachgewiesen.

Alle fünf Märkte stiegen von 22:30 bis 23:30 und fielen bereits zwischen 23:30 und 23:45. ETC stieg um 23:30 ein, ICP und ENA um 23:45. Vor jedem Einstieg wurde die letzte vollständige Kerze mit den 96 vorangegangenen Kerzen verglichen. Das Hoch dieser letzten Kerze lag relativ zur Eröffnung eine Stunde vor Einstieg bei ETC +2,86 %, ICP +2,03 %, ENA +4,01 %. Die Kerzen schlossen jeweils unter ihrer Eröffnung. Das Volumen erreichte 2,48 / 1,96 / 4,87 Mal den vorangegangenen Median. Diese drei ausgewählten Verlustfälle belegen weder ein generelles Muster noch eine identische Implementierung aller Bots.

## ECO153 · Gemeinsame Belastung

Am 22.12. um 23:45 entfielen 13.000 von 20.763,14 USDT offenem Einstiegsnominal auf drei Coins, insgesamt 62,61 %. Alle 13 Buchungen überschnitten sich bis zum ersten Ausstieg am 23.12. um 00:45. Intervalle enden exklusiv. Separat ausgewiesene vier Stunden bis 03:45 sind ein gemeinsames Marktfenster. Tatsächliche Modellhaltedauern reichen von einer bis acht Stunden. 26 von 26 Modellpreisen decken sich mit den Kerzeneröffnungen. Netto −517,10 USDT einschließlich 17,85 Gebühren und 0,37 Fundingaufwand. Keine doppelte Zählung über Konto- und Coinansichten. Die Daten belegen parallele Verluste, keine Ursache und keinen vermeidbaren Betrag.

## ECO154 · Nur isolierter Prototyp

inspect liest eine SQLite-Kopie im Lesemodus. Der Abgleich vergleicht vier Tabellen mit einem erneuten Lauf aus einem separat übergebenen Archiv. Bei Fehlern sperrt der Prototyp die simulierte Anfrage. Auch bei Übereinstimmung bleibt release falsch. restore schreibt ausschließlich in eine neue Datei und prüft das Ergebnis. Sieben synthetische Tests prüfen Normalfall, fehlende Buchung, fehlendes Ticket, Archivänderung, Überschreiben, Limit und defekte Datei. Der Test erzeugt seinen Referenzwert selbst. Für echten Betrieb fehlen eine unabhängige aktuelle Archivverwahrung, Schutz vor Rückspielen alter konsistenter Stände und atomare Kopplung an die Reservierung. Keine produktive Integration.

## ECO155 · Wirtschaftliche Einordnung

Rangliste155.csv sortiert nach realisiertem Netto relativ zum Anfangskapital. Konten ohne Abschlüsse stehen am Ende. 19 Konten bis 13:15, zwei Phasenkonten bis 01:00 Wien. marked enthält die offene Bewertung zusätzlich zum realisierten Ergebnis. Gebühren und signiertes Funding sind bereits in net enthalten. 75 Abschlüsse in 21 getrennten Konten ergeben −630,16 USDT. Die vier positiven Konten sind ALGO-Modelle mit überlappenden Einstiegen. Unterschiedliche Startzeiten, Expositionen, offene Positionen und fehlende Vollkosten verhindern einen risikogleichen Vergleich. Keine Kapitalzuteilung. Priorität haben der fehlende ALGO-Abschluss und die unabhängige Abnahme des Wiederanlaufs.

## Reproduktion im privaten Paket

Python 3.11+ mit Zeitzonendaten. GitHub enthält Code und Methodik. Rohdaten liegen im privaten Paket.

    sha256sum --quiet -c SHA256SUMS
    python -B end140/test140.py
    python -B end145/test145.py
    python -B end150/stress.py
    python -B end155/test155.py
    python -B end155/independent155.py | cmp - verify155/result.json
    python -B end155/before.py | cmp - before155.json
    python -B end155/report.py | cmp - result155.json
    python -B end155/report.py --csv | cmp - Rangliste155.csv
