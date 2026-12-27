# RE53–55 · Kryptokosten aus Österreich

Am 27.12.2026 zwischen 07:37:47 und 07:37:49 Uhr Wiener Zeit. Sechs Coins BTC, ETH, ADA, DOGE, SOL und XRP, 24 öffentliche Spotbücher mit je bis zu 25 Preisstufen pro Seite. [Auswertung](depth.csv) und [Rechnung](depth.py). Keine Kontoabfrage oder Order. Kein historischer Spread an den Signalzeitpunkten. Der Tarifvergleich ist auf die genannten Anbieter begrenzt.

| Markt und Tarif | Maker / Taker je Seite | Median für Kauf und Verkauf bei 166,67 | Median bei 1.000 |
|---|---:|---:|---:|
| Bitvavo USDC | 5 / 5 bp | 15,21 bp | 16,53 bp |
| OKX USDC mit X-Perps-Konto | 8 / 10 bp | 22,14 bp | 23,40 bp |
| OKX EUR mit X-Perps-Konto | 8 / 10 bp | 24,67 bp | 25,17 bp |
| Bitvavo EUR | 15 / 25 bp | 51,27 bp | 51,46 bp |
| OKX USDC ohne X-Perps-Konto | 20 / 35 bp | 72,14 bp | 73,40 bp |
| OKX EUR ohne X-Perps-Konto | 20 / 35 bp | 74,67 bp | 75,17 bp |
| Revolut X | 0 / 9 bp | kein vollständiger Vergleich | kein vollständiger Vergleich |

Die Mediane enthalten Taker auf beiden Seiten. Bei Bitvavo USDC entspricht der kleinere Median rund 0,25 USDC. Bei 1.000 USDC sind es 1,65 USDC. Der Spread zählt einmal pro Rundlauf, der Preis für mehrstufige Ausführungen steckt im gewichteten Kurs. Pro Buch gleiche Basismenge, berechnet aus dem Nominal in der jeweiligen Kurswährung geteilt durch den Mittelkurs. Keine Rundung auf Stückelungen, FX-, Transfer-, Latenz- oder Netzwerkgebühren. Kein erneuter Abzug des Spreads. Die Kosten einer anfänglichen USDC-Beschaffung und das Kursrisiko gegenüber EUR sind gesondert zu berücksichtigen. Gleiche Zahl in EUR und USDC entspricht nicht demselben Gegenwert.

| 166,67 USDC je Position | Bitvavo, bp | OKX günstiger Standardtarif, bp |
|---|---:|---:|
| BTC | 13,34 | 20,02 |
| ETH | 13,67 | 20,71 |
| SOL | 15,49 | 22,86 |
| XRP | 14,93 | 22,21 |
| ADA | 24,18 | 27,88 |
| DOGE | 26,46 | 22,06 |

Bitvavo USDC war bei fünf von sechs Märkten günstiger. Die geringsten unmittelbaren Taker-Kosten selbst für BTC lagen in dieser Momentaufnahme über der niedrigeren historischen Gewinnschwelle von ca. 4,16 bp für beide Seiten des gesamten 30-Minuten-Korbs. Diese Schwelle ist kein einzelner BTC-Wert. Bei Revolut X sind zwei reine Maker-Ausführungen provisionsfrei. Bei zwei Taker-Ausführungen fallen bereits 18 bp vor dem Spread an. Das öffentliche Orderbuch war wegen API-Limits nur bei einem der angefragten Paare verfügbar, deshalb fehlt der Anbieter im Buchvergleich.

## Belege und Nachrechnung

- [Bitvavo, Länder](https://support.bitvavo.com/hc/de/articles/4405238046993-In-welchen-L%C3%A4ndern-kann-ich-Bitvavo-nutzen) und [Gebühren](https://bitvavo.com/de/fees), [USDC-Handel](https://support.bitvavo.com/hc/en-us/articles/40814576056465-How-can-I-trade-with-USDC-in-Pro-Mode), [Märkte](https://api.bitvavo.com/v2/markets), [BTC-USDC Beispiel](https://api.bitvavo.com/v2/BTC-USDC/book?depth=25). Die sechs USDC-Paare hatten Status trading.
- [OKX EWR Spotgebühren](https://www.okx.com/en-eu/help/what-are-the-new-trading-fees-for-eea-users) und [BTC-USDC Buch](https://eea.okx.com/api/v5/market/books?instId=BTC-USDC&sz=25). Der jeweilige Kontostatus wurde nicht verifiziert. Keine Empfehlung zum Öffnen eines Derivatekontos.
- [Revolut X Österreich](https://www.revolut.com/de-AT/revolut-x/) und [REST-API](https://developer.revolut.com/docs/guides/crypto-exchange/introduction). Keine Annahme der Verfügbarkeit sämtlicher Binance-Paare.
- Für die Abrechnung aus der Tabelle gilt cost = buy − sell + (buy + sell) × fee_bp / 10000. Der Code verarbeitet gespeicherte API-Antworten. Die aggregierten gewichteten Kauf- und Verkaufssummen sind in der CSV enthalten. Die vollständigen fremden Orderbücher sind nicht im Repository. Eine neue Anfrage liefert einen neuen Marktstand.
