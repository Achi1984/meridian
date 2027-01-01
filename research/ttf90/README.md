# TTF61–90 | Top-100-Divergenz und Drawdown

Vorabplan [#3820](https://github.com/Achi1984/meridian/issues/3820) auf #3818. Alle 27 Rechnungen betreffen bekannte Entwicklungsdaten 2022–2026. Keine Regel nach Ergebnis gewählt. Keine Freigabe.

| Regel | Ende USDT | Max. Rückgang | 21 bp | 21 bp Dienstag |
|---|---:|---:|---:|---:|
| TTF30 | 2854,27 | −43,37 % | 2652,91 | 2781,13 |
| TTF40 fünf Altcoins | 3193,07 | −37,71 % | 2906,80 | 2791,68 |
| 61–65 Top 100 | 2727,14 | −37,09 % | 2506,62 | 2668,50 |
| Gleiche mittlere Zielquote | 2684,60 | −40,59 % | 2510,01 | 2619,28 |
| 66–70 Funding und OI | 2883,84 | −30,18 % | 2624,67 | 2672,24 |
| 71–75 Rotation in BTC | 2839,65 | −41,90 % | 2576,30 | 2656,66 |
| 76–80 Volatilitätsziel | 1424,19 | −25,98 % | 1352,79 | 1514,34 |
| 81–85 Volatilität und Top 100 | 1394,03 | −23,41 % | 1322,58 | 1496,15 |
| Halbe Basis | 1828,50 | −24,20 % | 1762,35 | 1799,13 |

## Konstruktion

Je 1000 USDT Spot, Cash unverzinst, 7 oder 21 Basispunkte je Seite inklusive modellierter Reibung. Wöchentlich zum Montag-Open UTC, alternativ Dienstag mit eingefrorenem Signal. Schlussverkauf und täglicher Schlusskurs-Drawdown. Das Handelsuniversum aus TTF30 bleibt rückblickend ausgewählt.

- TTF61–65 vergleicht jeweils die damaligen CoinMarketCap-Ränge 2–100 inklusive Stablecoins. Bei positiver BTC-Wochenrendite und weniger positiven Siebentagesrenditen als in der Vorwoche halbiert sich die Wochenposition. Beide Signale stammen vom Sonntag acht Tage vor dem Montag. 262 Archive, 261 Vergleiche, 32 Warnungen, davon 22 in 159 investierten Wochen. Indexwechsel können die Messung verändern. Historische Revisionen bleiben möglich. TTF40 verwendet dagegen tägliche SMA50-Breite und reagiert unter der Woche. Der Vergleich isoliert deshalb keinen reinen Effekt der Universumsgröße.
- TTF66–70 halbiert separat bei positiver Summe der letzten 21 BTCUSDT-Fundingraten bis Samstag und steigendem Open Interest in Kontrakten gegenüber dem vorigen Samstag 23:55 UTC. 262 gültige OI-Punkte, 71 investierte Warnwochen. Kein Funding im Spot-PnL.
- TTF71–75 ersetzt bei Top-100-Warnung den Altanteil durch BTC. TTF76–80 multipliziert die Zielgewichte mit min(1, 0,20 / annualisierte Stichprobenstreuung). 28 abgeschlossene Tagesrenditen des aktuellen Zielkorbs inklusive Cash, Faktor √365, ohne Hochhebeln. TTF81–85 multipliziert beide Schutzfaktoren.
- TTF86–90 prüft Dreifachkosten, Verzögerung, Jahre, entgangene Gewinne und Gegenrechnung. matched ist nur ein Vergleich mit nachträglich gleicher durchschnittlicher Zielquote von 42,82 %. Die Wochenrenditen in weekly.csv enthalten Wechselkosten am Wochenanfang. Deshalb können auch Folgewochen abweichen. impact summiert Prozentpunkte ohne Wiederanlage nach TTF60.

## Befund

Gegenüber matched senkt die Top-100-Regel den Rückgang um 3,50 Prozentpunkte. Ihr Mehrertrag von 42,54 USDT verschwindet bei dreifachen Kosten am Montag. Gegenüber TTF30 summieren sich vermiedene Verlustanteile auf 28,52 und entgangene Gewinnanteile auf 37,68 Prozentpunkte. Die Kombination gewinnt gegenüber halbem Einsatz nur 0,79 Prozentpunkte beim Drawdown und kostet 434,47 USDT Endwert. Kein Test erreicht höchstens 20 % Drawdown. Keine unabhängige Zukunftsvalidierung.

## Reproduktion

In research/ttf90 mit Python 3.11+ und curl. Ohne Rohdaten funktionieren `python -m unittest` und `python check.py`. Letzteres prüft Kalender, Warnungen und Endwerte aus dem Wochenjournal. Für den vollständigen Lauf die sechs Spot-CSV, sechs .hl und fundingRate.csv gemäß ../ttf60 in data/ bereitstellen. `mkdir -p cmc && python fetch.py && python experiment.py && python check.py`. Die Programme laden historische CoinMarketCap-Archive über ../ttf30/sources.py und Binance-Vision-Daten für OI und Dezember 2021 Funding. Keine externen Roharchive im PR. Hashes der TTF60-Eingaben, Basis und TTF40 werden geprüft. Bei fehlendem OI entfällt der Funding-Test.

Unabhängige Nachrechnung mittels Bisektion bestätigt alle drei Top-100-Endwerte und Rückgänge. Copilot #3823 lieferte für alle 261 Volatilitätsfaktoren maximal 2,23 × 10⁻¹⁶ Abweichung. Claude #3822 ist separat angefragt.
