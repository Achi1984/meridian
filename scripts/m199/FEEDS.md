# M19.80 und M19.84 · Öffentliche Daten für ALGO-Paper

Der Abruf in [feeds.py](feeds.py) benötigt Python mit Zeitzonendaten. Er verwendet nur öffentliche GET-Anfragen. Die Uhr wird vor und nach jedem Abruf geprüft. In den letzten 30 Sekunden vor dem Jahreswechsel in Wien beginnt keine neue Anfrage. Ab dem 31.12.2026 um 23:00 UTC bricht der Abruf ab.

## Messungen vom 26.12.2026

Zwei vollständige Momentaufnahmen im Entwicklungsumfeld zur abgeschlossenen Viertelstunde 19:00 UTC. Binance-Spot meldete 39,64 % aggressives Kaufvolumen und der USDT-Perpetual 46,48 %. Kein Kaufsignal. Der letzte verwendbare OI-Wert trug den Zeitstempel 18:55 UTC. Die 117 gelieferten Fünfminutenstände enthielten den vollständigen erforderlichen Neunstundenbereich. Die letzten drei abgerechneten OKX-Raten lagen vor.

| Abruf UTC | Geld | Brief | Abstand in Basispunkten | Alter bei Abruf | ALGO am besten Brief |
|---|---:|---:|---:|---:|---:|
| 19:10:44 | 0,10746 | 0,10747 | 0,931 | 81 ms | 990 |
| 19:11:07 | 0,10749 | 0,10751 | 1,860 | 112 ms | 480 |

Die beste Briefstufe allein reichte in beiden Fällen für weniger als 110 USDT. Für 1.000 USDT Einsatz muss die Simulation weitere Preisstufen berücksichtigen. Diese Daten belegen weder eine Ausführung noch die Erreichbarkeit von einem anderen Server aus. Das Alter ist die Differenz zwischen lokaler Uhr und Börsenzeitstempel, keine Messung der gesamten Ausführungsverzögerung.

## Datenvertrag

- OKX ALGO-USDT-SWAP. Instrument muss aktiv, linear und in USDT abgerechnet sein. Zehn ALGO pro Kontrakt, Losgröße ein Kontrakt. Orderbuch mit bis zu 50 Preisstufen pro Seite. Mengen in ALGO. Buchalter höchstens zehn Sekunden. Gekreuzte Kurse und unsortierte Stufen brechen den Aufruf ab.
- Die OKX-Kerzen verwenden Startzeitstempel. Intern ist der Schlüssel der Zeitpunkt unmittelbar nach Kerzenschluss. Nur abgeschlossene Kerzen zählen. Erforderlich sind die letzten 97 lückenlosen Viertelstunden. Signal gemäß M19.29 mit Median der 96 vorherigen Umsätze.
- Binance ALGOUSDT. Spot und USDT-Perpetual liefern den aggressiv gekauften Anteil am Basisvolumen derselben abgeschlossenen Viertelstunde. Spot höchstens 50 %, Perpetual strikt über 50 %. Bei null Volumen entsteht kein Signal. OI aus sumOpenInterest auf dem Fünfminutenraster mit fünf Minuten Abstand zum Entscheidungszeitpunkt.
- OKX-Funding aus realizedRate mit gemeldetem fundingTime. Eine Lücke von mehr als acht Stunden plus einer Minute führt zum Abbruch. Die Rückgabe umfasst 24 Stunden.
- snapshot() verlangt alle Quellen. snapshot(strict=False) kennzeichnet fehlende Binance-Daten im Feld errors. Ohne vollständige Spot- oder Perpetualkerze ist das Signal falsch. Fehlendes OI liefert ein leeres Verzeichnis. Die nachgelagerte Logik muss die Verlängerung dann unterlassen. Ungültige OKX-Daten führen immer zum Abbruch.
- Kein Übertrag eines Abrufs über eine Viertelstundengrenze. Eine Gesamtdauer über 60 Sekunden verwirft die Aufnahme. Alle Zeitstempel sind Unix-Millisekunden.

Aus diesem Verzeichnis vor der Sperre prüfen.

```sh
python -B -m unittest test_feeds -q
python -B feeds.py
```
