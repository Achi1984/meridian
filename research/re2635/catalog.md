# RE26–29 · Welche Einträge enthalten eine handelbare Regel?

## RE26 · Herkunft und Umfang

[Quantleak Systems](https://quantleak.zip/open-hf) liefert 187 Einträge. Alle elf Kategorien stimmen in der Anzahl mit dem Screenshot überein. Die Zuordnung zu Chiefy bleibt unbestätigt. Der Werbeplatz zählt nicht mit. [catalog.csv](catalog.csv) enthält Namen, Kategorien, Märkte und Lizenzhinweise des Vergleichskatalogs. Die Nummer ist die Position beim Abruf am 27.12.2026. Nur die verlinkten Projekte wurden zusätzlich auf GitHub nachgeschlagen. Leere Felder sind unbekannt. Die Projektangaben dokumentieren keine Renditen.

## RE27 · Alle 24 Einträge der Kategorie Live bot

Vorauswahl nach Funktion und Datenbedarf. Die Links führen zu konkreten GitHub-Ständen. Die Lizenzspalte beruht auf dem Kopf von LICENSE oder LICENSE.md an diesen Ständen, vier blieben offen. Die CSV behält die ursprünglichen Kataloghinweise. Keine der 24 GitHub-Abfragen meldete ein archiviertes Repository. Das Datum des gefundenen Commits in der CSV zeigt, wie alt einzelne Projekte trotzdem sind. Keine Freigabe zur Übernahme, keine Installation, keine Ausführung von Fremdcode und kein vollständiges Sicherheitsaudit.

| Nr. | Projekt | Lizenz | Bedeutung für Meridian |
|---:|---|---|---|
| 10 | [GROMO](https://github.com/zostaff/gromo/tree/c4433f32900f186b7bb60bde934f0cdf3e69a175) | offen | Solana-Neulistungen, mehrstufige Auswahl. Mit dem Migrationsscanner vergleichen, Zeitstempel und abgelehnte Coins fehlen. |
| 16 | [trading-bot](https://github.com/zostaff/trading-bot/tree/edcca6a347017a0aaaced99069a82ef3e1ca0346) | offen | Scalping ohne präzise Regel. Keine Replikation anhand des Namens. |
| 26 | [Krypto trading bot](https://github.com/ctubio/Krypto-trading-bot/tree/f592cc3cf9b3ca01f2cae2efe8eb0a9c18961e3f) | ISC | Market Making. Warteschlangenmodell vor jedem Vergleich mit LS11. |
| 27 | [mmb](https://github.com/purefinance/mmb/tree/536286244cf8e54b39b226ab8048ba07d43749c9) | GPL-3.0 | Quotierung in Rust. Börsenspezifische Ausführung getrennt prüfen. |
| 28 | [Tribeca](https://github.com/michaelgrosner/tribeca/tree/32f3f60887d9439c546cc701210fb9bb65867fb4) | ISC | Älterer Quoter. Letzter gefundener Commit 2018, nur Konzeptvergleich. |
| 29 | [OctoBot market making](https://github.com/Drakkar-Software/OctoBot-Market-Making/tree/688fc21c152f1a5a16e52a85a676d9bc8e83ca3a) | GPL-3.0 | Zweiseitige Spot-Limits. Inventar und Teilfüllungen gegenüber LS11 messen. |
| 32 | [godzilla](https://github.com/godzilla-foundation/godzilla-community/tree/ba1e1340a1d9ef1d2e46a50b6db13b32c4094d49) | Apache-2.0 | Funding und Market Making. C1 bleibt gesperrt, Funding lediglich Kostenfaktor. |
| 83 | [Trade Executor](https://github.com/tradingstrategy-ai/trade-executor/tree/968437157a2029a07dde3e3cef133e0d10ee63c4) | offen | DEX-Ausführung. Für den ETH/USDC-Vergleich sind Gas und Ausführung im Folgeblock erforderlich. |
| 84 | [Freqtrade](https://github.com/freqtrade/freqtrade/tree/6649ba69cc8067b7ac8e1ce5091e3cf7a9ca2c34) | GPL-3.0 | Software für Backtest und Paperbetrieb. Zeitliche Signalprüfung als Kontrollwerkzeug. |
| 85 | [Freqtrade strategies](https://github.com/freqtrade/freqtrade-strategies/tree/0e5ccccd543c2b1311b6efe829f419237cb5a26f) | GPL-3.0 | Mehrere Beispiele. Strategy001 als konkret lesbare Trendregel unten aufgeschlüsselt. |
| 86 | [NostalgiaForInfinity](https://github.com/iterativv/NostalgiaForInfinity/tree/cb0d610d9cd8b2d9b7615b77a796ecb50ae8c0da) | GPL-3.0 | Komplexe Freqtrade-Regel. Vor jeder Variantenbewertung alle Filter und die Version festhalten. |
| 87 | [Hummingbot](https://github.com/hummingbot/hummingbot/tree/3351adad0a09f6a57a202219d3e52fe794672421) | Apache-2.0 | Inventarabhängige Quotierung. Vergleich zu LS11 nur mit realistischen Füllungen. |
| 88 | [OctoBot](https://github.com/Drakkar-Software/OctoBot/tree/55dbd2f48ae2613445cec85cf0efe4a01627bd3a) | GPL-3.0 | Grid und regelmäßige Käufe. Inventarrisiko gegen Halten bei gleichem Kapital prüfen. |
| 89 | [Jesse](https://github.com/jesse-ai/jesse/tree/84008032798fbb0a02da6297827f52d530da869f) | MIT | Backtest-Engine. Signalzeit und Erstfüllung unabhängig kontrollieren. |
| 90 | [Passivbot](https://github.com/enarjord/passivbot/tree/ec674b99519068a3f56a5be74a50f530c03c5801) | Unlicense | Futures-Grid. Funding, Margin und offene Verluste sind für Spotvergleich ungeeignet. |
| 91 | [Superalgos](https://github.com/Superalgos/Superalgos/tree/9f0fb59edd4bae7afa08d06c366e0bcb48103aec) | Apache-2.0 | Visuelle Plattform. Keine einzelne aus dem Eintrag ableitbare Handelsregel. |
| 92 | [Lumibot](https://github.com/Lumiwealth/lumibot/tree/a25fe7cd20aa8c8a2f63bff8992e96589769b154) | GPL-3.0 | Brokerübergreifende Engine. Gemeinsamen Signalcode für Simulation und Paper prüfen. |
| 93 | [ThetaGang](https://github.com/brndnmtthws/thetagang/tree/f12027bf0838f5fd0fb647f3d3dabf41be0ecbef) | AGPL-3.0 | Options-Wheel. Zuteilung und Optionsprämien fehlen im Spotdatensatz. |
| 94 | [Binance trading bot](https://github.com/chrisleekr/binance-trading-bot/tree/3b73ba28cc36ea68d05934160fe05965633561bd) | Apache-2.0 | Spot-Grid mit nachgezogenen Orders. Preisverlauf innerhalb der Kerze erforderlich. |
| 95 | [OpenTrader](https://github.com/Open-Trader/opentrader/tree/8b8e24599599df214b12b4263553885854015b4b) | Apache-2.0 | Grid und gestaffelte Käufe. Gleicher Testbedarf wie OctoBot, kein weiteres unabhängiges Signal. |
| 96 | [PyCryptoBot](https://github.com/whittlem/pycryptobot/tree/1fa9aaef141725623899230daa585e17fa7ba007) | Apache-2.0 | Technische Indikatoren. Ohne feste Konfiguration nicht eindeutig reproduzierbar. |
| 97 | [Binance volatility bot](https://github.com/CyberPunkMetalHead/Binance-volatility-trading-bot/tree/c91fcdb016987676fd803041627d966385f23249) | MIT | Gerichtete Handelsspanne mit Abkühlphase. Überschneidung mit dem Runner, Details unten. |
| 98 | [easytrader](https://github.com/shidenggui/easytrader/tree/acd747c90d4581a96b798e619826012feefbdfe5) | offen | Chinesische Aktienbroker. Kein passendes Krypto-Signal. |
| 99 | [ctpbee](https://github.com/ctpbee/ctpbee/tree/0b5e141ae2179864c70eefdb4966ab80d9873eb2) | MIT | CTP-Futures-Schnittstelle. Keine BTC/ETH-Spotregel. |

## RE28 · Überschneidungen

Abgleich mit [#2776](https://github.com/Achi1984/meridian/pull/2776) und den Berichten [190](../../scripts/m19100/SOURCES190.md), [195](../../scripts/m19100/SOURCES195.md), [200](../../scripts/m19100/SOURCES200.md), [205](../../scripts/m19100/SOURCES205.md) und [210](../../scripts/m19100/SOURCES210.md) unter scripts/m19100. RE01–15 prüfte externe Journale, RE16–20 einfache Trends, RE21–25 Paarabweichung und Bollinger-Rückkehr. Die folgende Auswahl ist explorativ. Ein zweiter Quoter oder ein weiterer Trendfilter zählt nicht als unabhängige Bestätigung.

## RE29 · Drei Prüfungen am Quelltext

- [Freqtrade Strategy001](https://github.com/freqtrade/freqtrade-strategies/blob/0e5ccccd543c2b1311b6efe829f419237cb5a26f/user_data/strategies/Strategy001.py) nutzt 5-Minuten-Daten. EMA20 kreuzt nach oben über EMA50 und eine positive Heikin-Ashi-Kerze schließt über EMA20. Beim Signalausstieg kreuzt EMA50 **nach oben** über EMA100, während die negative Heikin-Ashi-Kerze unter EMA20 schließt. Zusätzlich greifen zeitgestaffelte Gewinnziele und ein Stop. Eine Vierstundenvariante wäre eine eigene Hypothese. Synthetische Heikin-Ashi-Preise dürfen keine Ausführungspreise werden.
- [Hummingbot Pure Market Making](https://github.com/hummingbot/hummingbot/blob/3351adad0a09f6a57a202219d3e52fe794672421/hummingbot/strategy/pure_market_making/pure_market_making.pyx) staffelt Geld- und Briefkurse um einen Referenzpreis und kann Mengen an den Bestand anpassen. Isoliert gegen konstante Mengen testen. Reihenfolge, Latenz und Teilfüllungen auf beiden Seiten identisch ansetzen. [HftBacktest](https://github.com/nkaz001/hftbacktest/tree/5f3ec40b2afb764e0fea112f941ed85523ef4e88) eignet sich als methodische Referenz. OHLC allein reicht dafür nicht.
- [Binance Volatility Bot](https://github.com/CyberPunkMetalHead/Binance-volatility-trading-bot/blob/c91fcdb016987676fd803041627d966385f23249/Binance%20Detect%20Moonings.py) bestimmt die relative Spanne zwischen Tief und Hoch und setzt ihr Vorzeichen anhand der zeitlichen Reihenfolge. Nach einem Signal begrenzt eine Wartezeit die Wiederholung. Dies ist ein konkreter Vergleich für den Runner. Eine einzelne Kerze verrät die Reihenfolge der Extremwerte nicht.

## RE32 · Öffentliche Datenquellen für die noch fehlenden Prüfungen

[Binance Public Data](https://github.com/binance/binance-public-data) stellt historische Trades und aggregierte Trades bereit. Ereignis-ID, Zeitauflösung und Lücken je Symbol prüfen. [Cryptofeed](https://github.com/bmoscon/cryptofeed) kann Orderbuch- und Trade-Ereignisse normalisieren. [CCXT](https://github.com/ccxt/ccxt) eignet sich zur Kontrolle von Marktbezeichnungen und Handelsgrenzen. Nur zeitlich passende Metadaten verwenden. Diese Verweise dokumentieren mögliche Datenwege, keine neu gestarteten Sammler.
