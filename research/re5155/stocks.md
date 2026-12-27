# RE55 · Aktien und ETFs aus Österreich

Stand 27.12.2026. Tarifvergleich für Privatkunden, ohne Kontoeröffnung oder Testorder. Die Beträge gelten für **einen Kauf und einen Verkauf** mit gleichem Nominal. Ein Basispunkt (bp) entspricht 0,01 %. Die beiden Spalten stehen für ein Sechstel des 1.000er-Kontos und das gesamte Konto. Jede Zeile rechnet in ihrer jeweiligen Währung. Es wurde kein Wechselkurs unterstellt.

| Anbieter und Fall | 166,67 | 1.000 | Was die Rechnung erfasst |
|---|---:|---:|---|
| Trading 212 Invest, EUR-Konto und EUR-ETF | 0 € | 0 € | Provision und Währungswechsel |
| Trading 212 Invest, EUR-Konto und USD-Aktie per API | 0,50 € | 3,00 € | Zwei Umrechnungen zu je 0,15 %, etwa 30 bp |
| XTB, EUR-Konto und EUR-ETF unter Umsatzgrenze | 0 € | 0 € | Provision und Währungswechsel, keine Handels-API |
| XTB, zwei Währungswechsel unter Umsatzgrenze | 1,67 € | 10,00 € | Zweimal 0,5 %, etwa 100 bp |
| IBKR Pro gestaffelt, US-Aktien in vorhandenem USD-Guthaben | ab 0,70 USD | ab 0,70 USD | Ganze Aktien bis 100 Stück, 42 bzw. 7 bp vor Fremdkosten |
| IBKR Pro gestaffelt, deutsche Börsen, EUR-Guthaben | ab 2,50 € | ab 2,50 € | Ganze Stücke, 150 bzw. 25 bp vor Fremdkosten |

**Die Tabelle zeigt keine garantierten Gesamtkosten.** Zusätzlich zählen Geld-Brief-Spanne, Kursänderung bis zur Ausführung, etwaige Börsen- und Regulierungskosten, lokale Transaktionssteuern und gegebenenfalls Marktdaten. Ein angenommener Gesamtspread von 2 bp und je 1 bp zusätzliche Slippage ergeben bei unverändertem Mittelkurs weitere 4 bp für beide Seiten zusammen. Das wären bei 166,67 € rund 0,07 €, bei 1.000 € rund 0,40 €. Dieses Rechenbeispiel ist kein gemessener Spread. Bei Abrechnung über tatsächlich handelbare Brief- und Geldkurse darf man den Spread nicht erneut abziehen.

## Erste Wahl für einen Long-Papertest in Euro

[Trading 212 nennt Österreich](https://helpcentre.trading212.com/hc/en-us/articles/12933782261917-What-are-the-supported-countries) als unterstütztes Land. Die [Gebührenübersicht](https://helpcentre.trading212.com/hc/en-us/articles/11471996799517-What-are-the-fees-in-the-Invest-ISAs-and-SIPP) nennt keine Invest-Provision und 0,15 % pro Umrechnung. Die [öffentliche API](https://docs.trading212.com/api/section/general-information/api-limitations) rechnet Orders ausschließlich in der Hauptwährung ab. Ein zusätzliches USD-Guthaben löst dieses Problem dort laut Dokumentation nicht. [Invest](https://helpcentre.trading212.com/hc/en-us/articles/360009036118-What-are-the-differences-between-CFD-and-Invest) bietet Aktien und ETFs ohne Leerverkauf. 

| Zielmarkt | Instrument im öffentlichen Brokerkatalog | EUR-Notierung mit ISIN |
|---|---|---|
| S&P 500 | [iShares Core S&P 500, SXR8.DE](https://www.trading212.com/trading-instruments/invest/SXR8.DE) | [IE00B5BMR087](https://live.deutsche-boerse.com/en/etf/ishares-core-s-p-500-ucits-etf-usd-acc?currency=EUR) |
| Nasdaq-100 | [iShares Nasdaq 100, SXRV.DE](https://www.trading212.com/trading-instruments/invest/SXRV.DE) | [IE00B53SZB19](https://live.deutsche-boerse.com/en/etf/ishares-nasdaq-100-ucits-etf-usd-acc?currency=EUR) |

Eine EUR-Notierung spart die Orderumrechnung bei EUR-Kontoführung. Das wirtschaftliche USD-Risiko der enthaltenen US-Aktien bleibt. Daten von SPY, QQQ oder einem Index erlauben einen Signaltest. Für eine belastbare Abrechnung braucht Meridian die jeweiligen europäischen ETF-Quotes, insbesondere während der Überschneidung von Xetra und US-Kassahandel. Zeitumstellungen pro Börse berücksichtigen. US-ETFs nicht pauschal als kaufbar einstufen. Für EU-Privatkunden sind die [Produktdokumente](https://www.interactivebrokers.ie/support/faq/content/key-information-documents-kid-1169366210) relevant.

Beim konkreten Konto müssen die API-Berechtigung, der API-Ticker, die Mindestmenge und eine mögliche Bruchstückausführung geprüft werden. Der Anbieter führt [Bruchstücke intern](https://helpcentre.trading212.com/hc/en-us/articles/9511997937437-Can-I-trade-with-fractional-shares) zum Referenzpreis aus. Eine [Limitorder](https://docs.trading212.com/api/orders/placelimitorder) belegt keine eigene Position in der Xetra-Warteschlange und keine Maker-Vergütung. Die [Scalping-Hinweise](https://helpcentre.trading212.com/hc/de-de/articles/360008682138-Ist-Scalping-auf-unserer-Plattform-erlaubt) nennen fünf Minuten oder weniger und verweisen auf Einschränkungen. Der Text enthält einen CFD-Hinweis. Die genaue Geltung für das jeweilige Invest-Konto bleibt offen. Den Fünf-Minuten-Test deshalb nur als Forschung werten.

## Alternativen und Einschränkungen

- **Interactive Brokers** unterstützt [Österreich](https://www.interactivebrokers.ie/en/accounts/open-account-country-list.php). Der [US-Tarif](https://www.interactivebrokers.ie/support/faq/content/much-charge-us-stocks-28238472) startet gestaffelt bei 0,0035 USD pro Aktie, mindestens 0,35 USD pro Auftrag. Im [Deutschland-Tarif](https://www.interactivebrokers.ie/de/pricing/commissions-stocks.php?region=europe) gelten in der ersten Stufe 0,05 % und mindestens 1,25 € pro Order. Bei [AutoFX](https://www.interactivebrokers.ie/support/faq/content/autofx-transactions-subject-commissions-commission-642225654) typischerweise 0,03 % Kursanpassung pro tatsächlich erfolgter Konversion, beim [manuellen Spotwechsel](https://www.interactivebrokers.ie/support/faq/content/much-charge-spot-currencies-43893342) mindestens 2 USD. Die [Client-Portal-Gateway-Anmeldung](https://www.interactivebrokers.com/support/faq/content/automate-web-api-authentication-process-629305686) verlangt für Privatkunden einen manuellen Login. Das ist bei reinem Serverbetrieb relevant.
- **XTB** beschreibt die [Eröffnung aus Österreich](https://www.xtb.com/de/ausbildung/wie-aktiviere-ich-mein-handelskonto). Der [ETF-Tarif](https://www.xtb.com/de/etf) gilt bis 100.000 € Monatsumsatz, danach 0,2 % und mindestens 10 € je Order. Bei 1.000 € je Richtung verbrauchen schon 50 vollständige Transaktionen den Freibetrag. XTB hat den [API-Zugang eingestellt](https://www.xtb.com/de/hilfe-center/handelsplattform/bietet-xtb-tools-zur-investment-automatisierung-an). Für einen autonomen Meridian-Bot scheidet dieser Weg aus.

**Fazit.** Für kleine automatisierte Long-Positionen in EUR hat Trading 212 Invest unter den drei verglichenen Anbietern die niedrigste ausgewiesene Kombination aus Provision und Umrechnung bei dokumentierter Orderschnittstelle. Ob die Gesamtausführung wirklich günstiger ist, bleibt ohne gleichzeitige Quotes und Ausführungen offen. Für Short- oder Maker-Strategien ist dies kein Nachweis der Eignung.
