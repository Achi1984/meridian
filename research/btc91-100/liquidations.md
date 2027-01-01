# BTC97–100 · Was ist bei BTC-Liquidationen direkt messbar?

**Datenstatus** · Der Prototyp hat am 1. Januar 2027 eine bestätigte öffentliche USD-M-Verbindung über 20 Sekunden beobachtet. Das Abonnement wurde bestätigt und der abschließende Ping beantwortet. Keine BTC-Meldung wurde empfangen. Das Gesamtvolumen bleibt unbekannt. Im Live-Test war keine Meldung auswertbar. Die getrennte historische Stichprobe steht in snapshot_totals.csv. Die kurzen Empfangstests ersetzen keine historische Serie. Die OI-Auswertung enthält daher keine aus diesen Daten abgeleiteten Liquidationsmerkmale.

## BTC97 · Beobachtung

Gemäß [Binance Market Streams, Liquidation Order Streams](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/ws-streams/market) liefert btcusdt@forceOrder pro 1.000 ms höchstens die größte Liquidationsorder. Mehrere gleichzeitig erzwungene Schließungen können unsichtbar bleiben. Sinkendes Open Interest allein trennt freiwillige und erzwungene Schließungen nicht.

## BTC98 · Zeitfolge und Datenqualität

Der Sammler verbindet sich mit wss://fstream.binance.com/market/stream. Er benötigt keine Zugangsdaten. Das lokale Zeitfeld received_ms wird beim Auslesen des WebSockets erfasst. exchange_ms entspricht E und trade_ms dem Feld T der Order, jeweils UTC-Unixzeit in Millisekunden. Für eine spätere Signalprüfung dürfen ausschließlich vor der Entscheidung empfangene Meldungen verwendet werden. Keine Zuordnung anhand einer späteren Historie. Kein Abonnement von Handelskonten.

Die SELL-Seite ist ein erzwungener Verkauf, BUY ein erzwungener Kauf. snapshot_usdt entspricht der bis dahin ausgeführten Menge z mal durchschnittlichem Ausführungspreis ap. Unausgeführte Mengen bleiben außen vor. Nur identische Nutzdaten werden innerhalb eines Aufrufs dedupliziert. Eindeutige Order-IDs fehlen. Mehrere Updates derselben Order sind denkbar, eine Addition ist daher keine belastbare Volumenschätzung.

## BTC99 · Lücken

Die JSONL-Datei protokolliert den Versuch, dessen Bestätigung, einzelne Meldungen und das Ende oder einen Fehler. Die Datei entsteht ausschließlich neu. Bei einem Fehler endet die Beobachtung mit gap und Rückgabecode 1. Ein fehlender Abschluss bedeutet ebenfalls unklare Abdeckung. Zwischen Abonnement und Ende wird nur der Transport beobachtet. Weder eine stille Verbindung noch ein Ping beweisen Vollständigkeit. total_usdt bleibt stets null im Sinne von fehlend. Bei einem Neustart eine neue Datei wählen und die Zwischenzeit als Lücke behandeln.

## BTC100 · Reproduktion

Python 3.11+ mit websockets 16.0 für den optionalen öffentlichen Kurztest. Die sechs lokalen Tests laufen ohne Netz und ohne externe Pakete. Der erste Verbindungsversuch mit fünf Sekunden Zeitlimit war zu kurz. Mit 15 Sekunden Verbindungsfrist folgten die oben beschriebene Bestätigung und der erfolgreiche Transporttest. Das Abonnement dauert höchstens 900 Sekunden pro Aufruf zuzüglich Verbindung und Abschluss. Keine automatische Aktivierung.

```sh
python -m unittest test_liquidations
python liquidations.py probe.jsonl --seconds 20
```
