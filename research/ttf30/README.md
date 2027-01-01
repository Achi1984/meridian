# TTF01–30 | Trendfolge mit relativer Stärke

Vorabplan [#3793](https://github.com/Achi1984/meridian/issues/3793). Alle Jahre waren bereits bekannt. Nur Entwicklungsrechnung. Keine Bot-Freigabe.

## Reproduktion

Im Verzeichnis research/ttf30 mit Python 3.11+ zuerst `python -m unittest` und `python verify.py`. Letzteres prüft das Wochenjournal offline, ohne Kursdateien. Für eine vollständige Neuberechnung gelten folgende Schritte.

1. Cubrik get_candles je BTC ETH SOL XRP ADA BNB gegen USDT, 1D, limit 500, end 2026-12-31. Rückwärts jeweils bis zum Vortag des ältesten Bars abfragen. 2020-12-23 bis 2026-12-31 UTC aufsteigend als data/SYMBOL.csv, ohne Kopf, LF, Datum YYYY-MM-DD,open,close,volume (JS Number.toString). Prüfsummen in report.json. Die externen Rohdaten sind nicht enthalten.
2. `python sources.py` lädt öffentliche [CoinMarketCap-Wochenarchive](https://coinmarketcap.com/historical/20220102/) in cmc/ und erstellt data/breadth.json. Fehlende oder ungültige Archive bleiben leer. `curl -fsSL 'https://api.alternative.me/fng/?limit=0' -o data/fng` für den [Crypto Fear & Greed Index von Alternative.me](https://alternative.me/crypto/fear-and-greed-index/).
3. `python study.py && python verify.py` schreibt Bericht und Journal neu. Hashes für die drei verwendeten wöchentlichen externen Messreihen und CSVs vergleichen. Historische Revisionen und damalige Veröffentlichungslatenz sind nicht unabhängig belegt.

## Prüfplan und Auswertung

- TTF01–05 Kalenderprüfung, 200 Tage Vorlauf, BTC über SMA200, mindestens drei von fünf Alts über SMA50, sonst schwacher Aufwärtstrend. Unter oder am SMA200 nur bei breitem Markt und BTC über SMA50 Erholung, sonst Cash.
- TTF06–10 Wochenwechsel, Phasenbeiträge, Jahresrenditen, täglicher Schlusskurs-Drawdown und Vergleich mit Halten und BTC-SMA200. Montag 00 UTC zum Modell-Open nach Sonntagsschluss. Voll investiert nur in breiten Aufwärtstrends, sonst 50 % BTC oder Cash. Start 1000 USDT, Kassahandel ohne Hebel, Rest unverzinst. Umschichtung auf Nettovermögen, 7 oder 14 Basispunkte je Seite inklusive modellierter Reibung, Schlussverkauf. Wechselkosten treffen die neue Phase, auch Cash. Keine Intraday- oder Orderbuchsimulation.
- TTF11–15 Sieben Tage nach Kerzenfarbe signierter Anteil am geschätzten Umsatz (Close × Volumen), BTC und gleiches Mittel der fünf Altcoins, Fear & Greed vom Samstag, Prüfung der Abdeckung und der folgenden Woche. Proxies messen Preisbewegung und Volumen, keine direkten Kauforders oder Meinungen.
- TTF16–20 Archiv vom vorangegangenen Sonntag mit acht Tagen Abstand zum Montag, eindeutige IDs und Ränge 1–100, Anteil positiv und Anteil stärker als BTC über sieben Tage unter den übrigen 99 inklusive Stablecoins. Fehlende Messungen ausgeschlossen. diagnostics enthält je Gruppe Anzahl, mittlere Bruttorendite in Prozentpunkten und Anzahl positiver Wochen. BTC und fear messen BTC, alt und beide Archivwerte den Mehrertrag der fünf Alts gegenüber BTC. Plus bedeutet größer als 0, 50 Indexpunkte bzw. 49,5 Coins. Letzte Teilwoche ausgeschlossen. Keine Signaloptimierung.
- TTF21–25 Rang nach 60-Tage-Rendite unter Alts über SMA50, Vorsprung gegenüber BTC, bei Gleichstand feste Reihenfolge wie oben. Im starken Trend nur bei positivem Vorsprung 50 % Alt und 50 % BTC, sonst 100 % BTC. Rotation und Coin-Gruppen messen den Bruttovorsprung des gewählten Altcoins gegenüber BTC. breadth7 isoliert die gleiche Phasenlogik ohne Altpositionen.
- TTF26–30 Je ein Ausschluss aus dem gesamten Universum (weiter mindestens drei) sowie nur aus dem Ranking bei identischer Marktbreite, doppelte Kosten, Dienstag mit eingefrorenem Sonntagssignal, unabhängige Kontrollen #3794 und #3795. Alle Szenarien dokumentiert. Keine Auswahl nach Gewinn. Die historische Top-100-Breite ist nur eine Diagnose. Das feste Handelsuniversum bleibt rückblickend ausgewählt.

## Ergebnis 2022–2026

Aus 1.000 wurden 2.854,27 USDT bei −43,37 % Drawdown. Ohne Rotation 1.761,28, bei reinem BTC-SMA200 1.982,69. Rotation lag in 37 von 78 vollständigen Wochen vor BTC, im Mittel +1,61 Prozentpunkte brutto auf dem Altcoin-Anteil. Die Austauschabhängigkeit ist groß. Allein der Ausschluss von XRP aus dem Ranking senkt den Endwert auf 1.887,37, der von ADA erhöht ihn auf 3.514,05. Das misst auch die Ersatzpositionen. Kein Anlass zum nachträglichen Streichen eines Coins.

Alle 261 Marktbreiten-Beobachtungen und 260 Fear-&-Greed-Werte verfügbar. In 260 vollständigen Wochen folgten auf positiven BTC-Umsatzdruck im Mittel +0,779 % BTC, sonst −0,176 %. Beim Altcoin-Druck +0,407 gegenüber −0,390 Prozentpunkten relativ zu BTC. Dagegen folgte auf eine Mehrheit stärkerer Top-100-Coins ein negativer relativer Mittelwert. Keine unabhängige Bestätigung, keine Anpassung der Regeln. Der Drawdown überschreitet das angestrebte Limit von 20 % deutlich.
