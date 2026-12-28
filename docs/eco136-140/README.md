# Meridian · ECO136–140 und IN04–06 · 28.12.2026

**Entscheidung ECO140** · Keine Freigabe. Dezember dient ausschließlich der Betriebsdiagnose. Daten für Forschung enden am 30.11.2026. Keine Modelländerung, Aktivierung oder Nutzung von 2027. M19.183 bleibt eingefroren. Claude und Copilot sind als externe Prüfer vorgesehen. Ihre Abnahmen stehen aus.

## ECO136 · ALGO 240

Der Eintrag um 10:15 Wien bleibt beim Journalstand 11:45 offen. Vier vorherige Abschlüsse ergeben +46,21 USDT, mit der offenen Bewertung +51,99 USDT. Das Modell nimmt den Eröffnungskurs der Kerze um 14:15. Der Archivleser verarbeitet nur vollständige Viertelstunden nach 90 Sekunden Puffer. Damit ist 14:31:30 der früheste rechnerische Abruf, der tatsächliche Lauf kann später stattfinden. Siehe proof/algo.txt. Dieses Paket startet keinen Lauf.

receipt.py erwartet den ersten Folgestand mit genau einem zusätzlichen Abschluss sowie das zugehörige Journal als JSON-Liste. Er prüft Zeit, Position, Gebühren, Brutto und Netto samt Kontodifferenz. Funding wird aus dem Journal übernommen. Kurs, Funding, Herkunft und rechtzeitige Handelbarkeit müssen separat anhand unabhängiger Quellen belegt werden. Eine fehlende Buchung bleibt offen oder ergibt einen Fehler. Keine Schätzung als Ersatz.

## ECO137 und ECO139 · Gemeinsame Belastung

21 getrennte V12-Konten im fixierten ECO135-Auszug, gemeinsamer Vergleich um 11:30. 74 Abschlüsse, 37 Kombinationen aus Coin und Einstiegszeit. Die größte Verlustgruppe ENA vom 22.12. um 23:45 ergibt über vier Konten −207,26 USDT netto. ALGO erreicht maximal 6.000 USDT, beim Vergleich sind es 5.000 USDT aus einem Einstieg in fünf Konten. MR, Cubrik und andere Konten sind hier nicht enthalten.

Spitze am 23.12. um 00:30 Wien mit 22.777,43 USDT Einstiegsnominal. Intervalle schließen den Exit aus. Die Rechnung summiert getrennte Buchungen bewusst ohne Verrechnung. Parallelstress auf Einstiegsnominale vor Kosten ergibt bei 1 % Bewegung gegen die Positionen 227,77 USDT und bei 5 % 1.138,87 USDT Verlust.

| Kapital USDT | Brutto in % | Fehlbetrag ohne Hebel USDT | 5 % Stress in % des Kapitals |
|---:|---:|---:|---:|
|1.000|2.277,74|21.777,43|113,89|
|10.000|227,77|12.777,43|11,39|
|50.000|45,55|0|2,28|

Die hypothetische Addition zeigt Doppelbelegungen. Sie bildet weder Margin, Liquidationen, realen Portfolioverlust noch einen Kapitalvorschlag ab. Kein belastbarer Ertragsnachweis oder Gesamtbudget für alle Bots.

## ECO138 · Reservierung

Eigenständiges SQLite-Testmodell mit positiven ganzzahligen Einheiten pro Los. Eigene leere Testdatenbank verwenden. Keine Migration von ECO133. Kein Anschluss an Bots. Reserviert werden offene und ausstehende Lose mit Gebühren, getrennten Nominalgrenzen je Coin und Gruppe sowie geschätztem Verlust inklusive Gebühren. Richtung wird nicht aufgerechnet. Gleicher Coin, Zeitpunkt in Millisekunden und Richtung sperren einen zweiten Antrag über Konten hinweg. Vorzeichen oder Instrumentwechsel ersetzen keine Gruppenprüfung.

Stabile Nachrichten-ID pro Ereignis. Füllungen als Differenz, Stornobestätigungen mit kumulierter Füllung je Ticket. Pro Ticket ein ausstehender Ausstieg mit der Anforderungs-ID als cycle. Stornoanträge geben nichts frei. Bestätigte Stornos löschen nur die Restorder. Fehler erfordern Abgleich vor weiterer Verarbeitung. Statische Stückwerte, keine Tagesverlustrechnung, keine Überwachung nachträglicher Kursänderungen oder Sicherung gegen manipulierte Daten. Keine produktive Sperre.

## IN04–06 · Datenzugang und Reihenfolge

1. ALGO-Beleg und geteiltes Budget zuerst klären. Keine neue Variante.
2. Treasury-Auktionen als Datenfrage offenhalten. Die Berichte bestätigen am 07.10. CUSIP 91282CRF0 mit 5,300 % und am 10.11. 91282CRX1 mit 5,020 %. PDF-Erstellung 135 bzw. 39 Sekunden nach Gebotsschluss. Das API-Feld updatedTimestamp hat keine eindeutige Zeitzone. Weder PDF noch Update belegen Erstveröffentlichung oder Empfang. Zwei Dokumente sind eine Quellenprobe.
3. IEF als ETF-Datenprobe. Der unten dokumentierte anonyme SIP-Abruf ergab HTTP 401. Das begründet keine allgemeine Aussage über kostenlose Zugangsmöglichkeiten. Vor einem Test sind rechtmäßig verfügbare historische Geld- und Briefkurse mit Größen, Marktdeckung, Zeit und Lückenprotokoll sowie der belegte Erstempfang nötig. Keine Registrierung oder Datenbestellung.
4. Quartalszahlen zurückstellen, bis historische Konsensstände vor Bekanntgabe nachweisbar sind. WLD und Gold bleiben mangels unabhängiger Bestätigung zurückgestellt. Keine Renditerangfolge.

- https://www.treasurydirect.gov/instit/annceresult/press/preanre/2026/R_20261007_2.pdf
- https://www.treasurydirect.gov/instit/annceresult/press/preanre/2026/R_20261110_1.pdf
- https://www.treasurydirect.gov/TA_WS/securities/auctioned?format=json&type=Note&fromdate=10/01/2026&todate=11/30/2026
- https://data.alpaca.markets/v2/stocks/IEF/quotes?start=2026-11-10T18%3A03%3A35Z&end=2026-11-10T18%3A04%3A35Z&feed=sip&limit=10

## Reproduktion aus dem privaten Paket

Python 3.11+, Zeitzonendaten und Poppler. Auf GitHub steht der Code ohne private Rohdaten. SHA256SUMS prüft lokale Konsistenz. Authentizität der Quelle erfordert zusätzlich den unabhängigen Abgleich. Test140 läuft auch allein im Codeverzeichnis.

    sha256sum --quiet -c SHA256SUMS
    python -B end140/test140.py
    python -B end140/recheck.py | cmp - verify140/result.json
    python -B end140/assessment.py | cmp - assessment140.json
    python -B end140/sources.py | cmp - sources140.json
    python -B end140/receipt.py raw140/algo.json raw130/v12-algo-240/52266938593-1.json
