# M18.24 · Übertragbarkeit von Binance USD-M auf Bybit und OKX

Stand 26.12.2026, Europe/Vienna. Nur archivierte Beobachtungen bis November 2026. Ab 01.01.2027 ohne Auswertung stoppen. Die Prüfungen verwenden weder Börsenzugänge noch Kontodaten. Die fremden Börsen werden anhand von Binance-Signalzeiten untersucht. Eine eigenständige Signalerzeugung und ein vollständiger Kontolauf auf den anderen Börsen bleiben offen.

## Geld- und Briefseite am Monatsersten

Auswahl aller 31 ursprünglichen ungehedgten Kandidatenbuchungen bei einfachen Kosten mit Einstieg an einem Monatsersten, verteilt auf 17 UTC-Tage. Die öffentlichen Tardis-Beispiele sind auf diese Kalenderstichprobe beschränkt. Keine Auswahl nach Gewinn. Geprüft wurde die erste gültige positive Quote im Zeitraum 00:00:00 bis vor 00:01:00 UTC, wobei Börsenzeitstempel und Empfang bei Tardis innerhalb des Fensters liegen müssen. Messung ex post, keine Nutzung als Filter. Es handelt sich nicht um simultan garantierte Ausführungskurse. Symbolzuordnung direkt mit USDT-Paar bzw. BASE-USDT-SWAP ohne nachträgliche Umdeutung von Multiplikatoren.

| Beobachtung | Binance | Bybit | OKX |
|---|---:|---:|---:|
| Gültige Quotes von 31 | 31 | 25 | 14 |
| Davon Rang 151–200 von 8 | 8 | 7 | 2 |
| Median voller Spread aller verfügbaren Quotes in Basispunkten | 2,86 | 4,84 | 3,34 |
| Median voller Spread bei 11 gemeinsamen IDs in Basispunkten | 2,42 | 4,84 | 2,42 |

Der volle Spread entspricht 20.000 × (Ask − Bid) / (Ask + Bid). Ein Basispunkt entspricht 0,01 %. Die sechs Bybit-Lücken waren HTTP 400. Bei OKX waren es 16 HTTP 400 und eine Datei ohne passende Quote. Daraus folgt keine gesicherte Nichtnotierung. Die späteste erste gültige Binance-Quote wurde nach 14,65 Sekunden empfangen. Bei vier Binance-IDs (425, 427, 5221 und 14401) lag die sichtbare Menge am besten Geldkurs bewertet in USDT unter dem geplanten Short-Nominal. Tieferliegende Gebote und Ausführungskosten sind daraus nicht bestimmbar. Die OKX-Mengen sind Kontrakte und werden ohne historische Kontraktgrößen nicht in USDT umgerechnet. Die ersten Quotes bestätigen weder tatsächliche Fills noch Slippage.

## Separater OKX-Vergleich anhand von Handelstransaktionen

Dieselbe geschichtete Stichprobe aus micro.csv mit je zehn Kandidaten je Zeitraum und Ranggruppe. Für 80 Zuordnungen wurden historische OKX-Tagesarchive abgefragt. Für 29 lagen lesbare Transaktionen sowohl in der ersten UTC-Minute des Einstiegstags als auch in der Minute ab 01:00 UTC vor. 43 Anfragen lieferten HTTP 404. Acht Archive lieferten unter dem geprüften Schema kein vollständiges Zeitpaar. Der Zeitvergleich basiert auf den Millisekunden der Transaktionen und nicht auf dem Kalendertag im Archivnamen. Als Preis dient die erste Transaktion der jeweiligen Minute. Binance-Vergleich aus den rohen 1h-Renditen von M18.23. Keine abweichende Halteregel für das Konto, keine Gebühren- oder Funding-Modellierung in dieser reinen Datenprüfung.

| Zeitraum | Paarzahl | Davon Rang 151–200 | Ø OKX 1h | Ø Binance 1h | Median absoluter Abstand |
|---|---:|---:|---:|---:|---:|
| 2021–23 | 20 | 5 | +0,614 % | +0,579 % | 6,37 bp |
| 2024–26 | 9 | 3 | −0,077 % | −0,038 % | 4,26 bp |
| Gesamt | 29 | 8 | +0,399 % | +0,387 % | 6,03 bp |

Die Richtung der 1h-Rendite stimmte auf allen 29 verfügbaren Paaren überein. Das ist eine selektive Teilprüfung. Gerade in der späten Zielgruppe fehlen sieben von zehn Zuordnungen. Die übrigen Beobachtungen werden weder als Nullrenditen noch als Delistings gewertet.

## Grenzen und Wiederholung

Öffentliche historische Testanfragen für BTCUSDT bzw. BTC-USDT-SWAP am 01.01.2024 UTC ergaben HTTP 403 für Bybit public.bybit.com/trading, V5 market/kline, V5 market/funding/history sowie OKX V5 market/history-candles und public/funding-rate-history. Tardis derivative_ticker für beide BTC-Kontrakte war an diesem Monatsersten erreichbar. Einzelne Tickerdaten liefern keine über alle Tage belegten abgerechneten Fundingzahlungen. Kein belegter vollständiger historischer Bestand mit börseneigenen Umsatzrängen einschließlich ausgelaufener Kontrakte, Betas, Ausführungen und Funding. Frühere M15-Bybit-Journale betreffen andere Einstiege. Die Ergebnisse erlauben keine Aussage über die Nettoprofitabilität auf Bybit oder OKX.

- Tardis-Archive unter https://datasets.tardis.dev/v1/{venue}/quotes/YYYY/MM/DD/{symbol}.csv.gz mit venue binance-futures, bybit und okex-swap. In venues.csv stehen ausschließlich öffentliche Kursmerkmale und simulierte Einstiegsnominale. Zeitdifferenzen in Millisekunden ab 00 UTC. band 0–3 für Ränge 31–50, 51–100, 101–150 und 151–200.
- OKX unter https://static.okx.com/cdn/okex/traderecords/trades/daily/YYYYMMDD/{symbol}-trades-YYYY-MM-DD.zip.
- Aus m1824 mit Python 3 und den lokalen Vorläuferdaten ../m1823/ledger.csv und ../v44/events18.csv generiert python venues.py die Quotentabelle. python venues.py --okx verwendet zusätzlich micro.csv und ../m1823/squeeze.csv. Die Konsolenspalten enthalten Zeitblock, Ranggruppe, Anzahl, mediane Zahl der Trades in der ersten Minute, mediane Wartezeit bis zur ersten Transaktion in Sekunden, mittlere OKX- und Binance-Rendite, medianen absoluten Renditeabstand sowie Zahl gleicher Richtungen. Renditen als Dezimalwerte.
