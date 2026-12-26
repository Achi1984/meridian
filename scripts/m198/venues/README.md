# M19.76 · Ist die OI-Richtung börsenübergreifend gleich?

**Keine automatische Ersatzquelle für Binance.** [Messpaare](pairs.csv) zu den [123 ALGO-Signalen](../../m197/signals.csv). Je Markt messen wir die relative Änderung der offenen Kontrakte zwischen fünf Minuten vor dem Signal und 235 Minuten danach. Der Filter verlangt einen strikten Anstieg. Absolute Positionsgrößen verschiedener Kontrakte wären schwer vergleichbar. Die Stichproben sind klein und überlappen sich. Sie erlauben keine Aussage über einen Gewinnvorteil.

Gate deckt im rollierenden 180-Tage-Fenster vom 26.12.2026 genau 13 Signale ab. Die Schnittstelle lehnte ältere Daten ab. Bei 9 von 13 stimmt die Entscheidung mit Binance überein. Unter den fünf Signalen mit erfüllter Kursbedingung waren es drei. Beim Signal vom 06.12.2026 um 16:45 UTC fiel das OI auf beiden Börsen (Gate −6,20 %, Binance −2,07 %). Am 04.07. um 15:45 UTC hätte nur Gate verlängert, am 04.11. um 15:30 UTC nur Binance. Die Gate-Zeitstempel liegen exakt auf dem Raster. Historische Empfangszeiten sind unbekannt. Die fünf Minuten Abstand zum Entscheidungszeitpunkt sind eine Annahme.

Bei drei der vier Signale an Monatsersten lagen Bybit-Archivdaten vor. Für den 01.12.2026 begrenzte der Anbieter die Abfragen (HTTP 429). Am 01.05.2022, 01.04.2026 und 01.09.2026 stieg das OI bei Bybit jeweils bei fallendem Binance-OI. Nur die beiden ersten Signale erfüllten auch die Kursbedingung.

Für Bybit war der direkte API-Zugriff blockiert. Die öffentlichen Tardis-Stichproben umfassen nur Monatserste. Wir verwenden die letzte Meldung, deren lokaler Empfangszeitpunkt und Börsenzeitpunkt bei der Messung höchstens fünf Minuten zurücklagen. Die Altersspalten nennen Millisekunden seit Empfang. Bei Gate bezeichnet die Null lediglich die Rasterabweichung. Die Vergleiche dienen ausschließlich der Diagnose.

## Reproduktion

Die CSV hält Anfangs- und Endstand sowie die SHA-256-Prüfsumme der jeweiligen Rohantwort fest. Die Tests prüfen diese Rechenwege auch nach Ablauf der Datenverfügbarkeit. Rohabfragen vor 2027 aus diesem Ordner, solange die Zeitfenster noch abrufbar sind. Gate-Terminmärkte über [contract_stats](https://api.gateio.ws/api/v4/futures/usdt/contract_stats?contract=ALGO_USDT&from=1796575200&to=1796589600&interval=5m&limit=100), Bybit über Tardis.

```sh
python -B -m unittest -q
python -B compare.py fetch /tmp/venue8
python -B compare.py bybit /tmp/venue8
python -B compare.py export /tmp/venue8 /tmp/pairs.csv
cmp pairs.csv /tmp/pairs.csv
```
