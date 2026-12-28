# IN01–03 · Quellenprüfung und Unabhängigkeit

Die Stichproben prüfen Verfügbarkeit und Zuordnung. Kein Renditetest, keine Parametersuche. Entwicklungsdaten höchstens bis 30.11.2026. Keine Aktivierung.

## IN01 · Zehnjährige US-Anleihen

Zwei nominale zehnjährige Auktionen vom 07.10. und 10.11.2026 in der TreasuryDirect-Stichprobe. Darunter eine Wiedereröffnung mit kürzerer Restlaufzeit. Maßgeblich ist die ursprüngliche Laufzeit. Fiscal Data stimmte für Oktober bei CUSIP, Datum und Rendite überein. Die vorliegende Antwort endete am 22.10. trotz Zeitraum bis 30.11. Die Nachabfrage für 91282CRX1 war leer. Das ist eine Lücke in den abgerufenen Belegen, keine Aussage über die Durchführung der Auktion. Der Aktualisierungszeitpunkt und das Ende der Bietfrist belegen keine erste Empfangszeit.

Offen bleiben ein unveränderlicher Erstbeleg des Ergebnisses und handelbare, zeitgleiche ETF-Quotes samt Nutzungsrecht. Keine kostenpflichtigen Daten beschaffen. Erst bei verlässlichem Archiv prüfen, ob eine realistische Fallzahl erreichbar ist. Keine Freigabe.

- https://www.treasurydirect.gov/TA_WS/securities/auctioned?format=json&type=Note&fromdate=10/01/2026&todate=11/30/2026
- https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query?filter=auction_date:gte:2026-10-01,auction_date:lte:2026-11-30&page%5Bsize%5D=200
- https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query?filter=cusip:eq:91282CRX1,auction_date:lte:2026-11-30
- https://docs.alpaca.markets/us/reference/stockquotes-1

## IN02 · Quartalszahlen

Vier IBM-Berichtstage im Demoauszug stimmen kalendergenau mit 8-K-Meldungen unter Item 2.02 überein. Eine weitere Meldung am 14.07. wäre durch die reine Formularauswahl zusätzlich erfasst worden. Vier Apple-Einträge dienen nur als zweite Formatprobe. Der SEC-Eingang ist nicht zwingend der erste öffentliche Zeitpunkt. Der beobachtete EPS-Datensatz enthält keine versionierte, vor Veröffentlichung festgeschriebene Schätzung. Vor einem Test fehlen konsistente EPS-Definition, damalige Schätzung, Erstmeldung und unabhängige Revisionshistorie. Zurückstellen.

- https://data.sec.gov/submissions/CIK0000051143.json
- https://data.sec.gov/submissions/CIK0000320193.json
- https://www.alphavantage.co/query?function=EARNINGS&symbol=IBM&apikey=demo

## IN03 · Welche Quellen sind eigenständig?

Beide 5.000er-Portfolios enthalten zusammen 19 Einstiege. Alle 19 kommen bereits in Einzelkonten vor. Neun Ereignisse teilen die Portfolios direkt miteinander. Ein anderer Ausstieg kann das Ergebnis ändern, ohne eine unabhängige Quelle zu schaffen. MR08 und MR09 teilen ebenfalls das H-Ereignis. Zeitgleichheit ist nur ein erster Filter. Bei abweichenden Millisekunden, verwandten Instrumenten und gemeinsamen Marktbewegungen ist weitere Abhängigkeit möglich.

Die frühen Meridian-Studien über Basis und Indexnachfrage sind in der Strategieübersicht bereits als H9 und H11 erfasst. M19.183 bleibt eingefroren. WLD und die beiden Goldinstrumente liefern keine unabhängige Bestätigung für ALGO. Für eine Rangfolge unabhängiger Quellen fehlen synchronisierte Renditen, Vollkosten und ausreichende getrennte Ereignisse. Priorität hat die technische Trennung von Einzel- und Portfolioereignissen. Danach hat die Auktionsquelle als neue Forschungsfrage Vorrang vor den Quartalszahlen.
