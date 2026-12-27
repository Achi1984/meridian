# RE55 · Märkte außerhalb von Krypto

Recherche vom 27.12.2026 für einen österreichischen Privatanleger. **Zuerst die handelbare Größe prüfen.** Bei 1.000 USD Gesamtwert und sechs gleichen Anteilen bleiben 166,67 USD Nominal pro Position. Eine kleine Margin kann erheblich mehr Marktwert bewegen. Hebel würde den Vergleich mit dem bisherigen Test verfälschen.

## CFDs im Tageshandel

Die Referenzkurse dienen nur der Rechnung. Bei sofortigem Kauf und Verkauf mit gleichem Mittelkurs und konstantem Spread fällt insgesamt ein voller Spread an. Ein Basispunkt entspricht 0,01 % des Nominals. Zusätzliche Slippage, Umrechnung, Finanzierung, Daten und fixe Infrastrukturkosten fehlen in dieser ersten Rechnung.

| Markt und Konto | Annahme | Hin und zurück vor Extras | Pro 1.000 USD theoretisch |
|---|---|---:|---:|
| Pepperstone EU NAS100 Razor | 1 Punkt Ø bei 25.000 | 0,40 bp | 0,040 USD |
| IG Österreich US Tech 100 | 1,4 Punkte laut Hauptzeit-Tarif bei 25.000 | 0,56 bp | 0,056 USD |
| Pepperstone EU US500 Razor | 0,4 Punkte Ø bei 6.000 | 0,67 bp | 0,067 USD |
| Pepperstone EU Gold Standard | 0,23 USD Ø je Unze bei 3.000 USD | 0,77 bp | 0,077 USD |
| Pepperstone EUR/USD Standard | 1,1 Pips Ø bei 1,1000, deutsche Referenz | 1,00 bp | 0,100 USD |

Die letzte Spalte normiert die Beträge und ist kein ausführbares Angebot. Der angegebene Indexspread von IG steigt je nach Handelszeit auf 2,9 oder 6 Punkte. Selbst 0,5 bp zusätzliche Slippage pro Seite erhöhen das NAS100-Beispiel von 0,40 auf 1,40 bp. Der Durchschnitt über alle Handelsstunden kann gerade bei Ausbrüchen deutlich zu niedrig sein.

- **Pepperstone.** Die [Länderliste](https://partnership.pepperstone.com/en/affiliates-program/) führt Österreich. Die [EU-Preise](https://pepperstone.com/en-eu/ways-to-trade/pricing/), [Indizes](https://pepperstone.com/en-eu/markets/index-cfds/) und [Metalle](https://pepperstone.com/en-eu/markets/commodities/spreads/) beziehen sich auf die europäische Gesellschaft mit CySEC-Lizenz 388/20 und Spread-Daten vom August 2026. Vor Nutzung Gesellschaft, Tarif und Mindestmenge für die konkrete Kontoart bestätigen. Die [deutsche FX-Tabelle](https://pepperstone.com/de-de/trading-ansaetze/kosten/) ist eine Vergleichsgröße. Bei 1.000 EUR Volumen und 0,1 Pip Rohspread kosten EUR/USD rechnerisch 0,01 USD Spread plus etwa 0,07 USD bei 3,50 USD je Standardlot und Seite, proportional ohne Rundung. Das ergibt rund 0,73 bp bei 1,1000. Mindestgrößen sind instrumentabhängig, 0,01 Lot ist nur ein typischer Anhaltspunkt. Bei 100 Unzen pro Lot bedeutete dies für Gold bereits 3.000 USD im Beispiel. Für Gold auf Razor zusätzlich Provision berücksichtigen. [Kontraktbeispiel](https://files.pepperstone.com/legal/CYSEC/Costs_and_Charges_Information_Examples.pdf) · [cTrader](https://pepperstone.com/en-eu/platforms/trading-platforms/ctrader/) · [Open API mit getrenntem Demo-Endpunkt](https://help.ctrader.com/open-api/proxies-endpoints/).
- **IG Österreich.** [US Tech 100](https://www.ig.com/at/indizes/markets-indizes/us-tech-100) weist 0,01 Mindestgröße bei 100 USD je Punkt aus. Bereits 1 USD pro Punkt bedeutet hier 25.000 USD Marktwert. Bei 5 % Margin wären 1.250 USD erforderlich. [Handelszeittarife](https://www.ig.com/at_hilfe-und-support/de/articles/839211-wie-lauten-die-cfd-produktinformationen-fur-indizes) · [REST und Streaming](https://www.ig.com/at/handelsplattformen/apis).
- **Capital.com Österreich.** Die [MT5-Spezifikation](https://img.capital.com/docs/MT5-contract-specification-1-.pdf) zeigt für US500 und US100 Multiplikator 1 sowie 0,01 Lot Mindestgröße und Schritt. Daraus folgen beispielhaft 60 bzw. 250 USD Mindestnominal. Zwei US500-Schritte wären 120 USD. Die [allgemeine Hilfe](https://help.capital.com/hc/de/articles/4403989787538-Was-ist-die-Mindesthandelsgr%C3%B6%C3%9Fe) nennt indexabhängig auch 0,1 und bei Devisen beispielsweise 500 Einheiten. Die MT5-Werte lassen sich daher nicht auf das österreichische [REST-Demokonto](https://open-api.capital.com/) übertragen. Vorher instrumentenspezifische Mindestmenge, Schritt, Multiplikator und Geld-/Briefkurs dort abrufen. Das [österreichische Rechenbeispiel](https://capital.com/de-at/ways-to-trade/pricing) verwendet 0,6 Pip für EUR/USD. Bei 500 EUR wären das 0,03 USD, kein bestätigter Durchschnitt. Der [Umrechnungsaufschlag](https://capital.com/de-at/ways-to-trade/fees-and-charges/cfd-and-ko) beträgt für Privatkunden 0,7 % des Wechselkurses beim tatsächlich umgerechneten Betrag.

## Börslicher Handel über Interactive Brokers

[Österreich steht auf der Länderliste](https://www.interactivebrokers.ie/en/accounts/open-account-country-list.php). [Web- und TWS-API](https://www.interactivebrokers.ie/en/trading/ib-api.php) sind verfügbar. Instrumentfreigaben, Kurspakete und laufende Sitzung separat prüfen. Bei [Spot-FX](https://interactivebrokers.ie/en/pricing/commissions-spot-currencies.php) liegen allein die Mindestprovisionen im ersten Tarif bei 2 USD je Order und somit bei 40 bp auf 1.000 USD hin und zurück.

Für je einen CME-Kontrakt im ersten IBKR-Tarif ohne Give-up fallen zweimal 0,25 USD Provision, 0,35 USD Börsenkosten und 0,01 USD regulatorische Gebühr an. Das ergibt 1,22 USD zuzüglich Spread, Slippage und möglicher weiterer Entgelte. Beispiel mit einem Tick Spread, ohne Übernachtposition oder Rollvorgang.

| Kontrakt | Beispielkurs | Mindestnominal | Tickwert | Gesamt mit einem Tick | bp |
|---|---:|---:|---:|---:|---:|
| S&P 500 Micro MES | 6.000 | 30.000 USD | 1,25 USD | 2,47 USD | 0,82 |
| Nasdaq-100 Micro MNQ | 25.000 | 50.000 USD | 0,50 USD | 1,72 USD | 0,34 |
| S&P 500 E-nano NES | 6.000 | 3.000 USD | 0,25 USD | 1,47 USD | 4,90 |
| Nasdaq-100 E-nano NNQ | 25.000 | 5.000 USD | 0,10 USD | 1,32 USD | 2,64 |

[Provisionen](https://www.interactivebrokers.ie/en/pricing/commissions-futures.php?re=amer) · [CME und NFA](https://us1.interactivebrokers.com/en/accounts/fees/CME.php) · [CME-Größen und Ticks](https://www.cmegroup.com/articles/faqs/faq-e-nano-equity-index-futures.html) · [Nasdaq-Kontrakte](https://www.cmegroup.com/markets/equities/nasdaq/nasdaq-futures.html). Die niedrigen Basispunkte des MNQ resultieren aus seiner hohen Kontraktgröße. Alle vier überschreiten den vorgegebenen ungehebelten Marktwert.

