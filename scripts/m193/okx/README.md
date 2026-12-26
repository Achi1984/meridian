# OKX · Mehrjahresdaten zu #2615

Das Skript ergänzt die geprüften Jahresreihen aus #2610 und #2613 rückwärts. Je Markt endet die Datenreihe am 20.12.2026 um 23:45 UTC. Volumen in Kontrakten. Die Auswertung verwendet exakt dieselben letzten 35.040 Viertelstunden je Markt.

| USDT-Swap | Beginn UTC | Kerzen | Fundingtermine | Bestätigte überlappende Raten |
|---|---|---:|---:|---:|
| ALGO | 01.01.2024 | 104.160 | 3.255 | 32 |
| ETH | 01.01.2024 | 104.160 | 3.255 | 32 |
| ENA | 01.10.2025 | 42.816 | 2.458 | 64 |

**ENA** war auf OKX erst ab 17.09.2025 verfügbar. Die [Instrumentabfrage](https://www.okx.com/api/v5/public/instruments?instType=SWAP&instId=ENA-USDT-SWAP) ergab den Listungszeitpunkt 07:30:00,364 UTC. Die erste [Viertelstundenkerze](https://www.okx.com/api/v5/market/history-candles?instId=ENA-USDT-SWAP&bar=15m&after=1758175200000&limit=300) beginnt um 07:30 Uhr, die erste [Fundingbuchung](https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/202509/ENA-USDT-SWAP-fundingrates-2025-09.zip?v=1001) um 08:00 Uhr. Oktober 2025 ist folglich der erste vollständige gemeinsame Monat. Ein neues Zeitraster ab 09.10.2026 08:00 UTC verlängert das Fundingintervall von vier auf acht Stunden.

Für ETH und ALGO beträgt das Fundingintervall durchgehend acht Stunden. In frühen [OKX-Monatsdateien](https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/202401/ALGO-USDT-SWAP-fundingrates-2024-01.zip?v=1001) liegen 49 ETH- und 50 ALGO-Buchungszeiten um höchstens eine bzw. sieben Sekunden nach dem nominalen vollen Abrechnungstermin. Die Simulation ordnet diese Raten dem nominalen Termin zu. Das kann bei exakt zeitgleichen Ein- oder Ausstiegen die Abrechnung gegenüber einer sekundengenauen Simulation ändern. Keine Rate wurde interpoliert. Die Prüfung kontrolliert das vollständige Zeitraster, Eindeutigkeit, Überschneidungen und SHA-256 der drei Ausgangs- und Zielreihen.

## Reproduktion

Mit Python 3.12 und curl vor dem Jahreswechsel in Wien aus diesem Verzeichnis starten. Die [ALGO-Jahresdatei](../../m19/okx/README.md) als ALGO.json und die [ETH- und ENA-Jahresdateien](../../m192/okx/README.md) als ETH.json und ENA.json unter /tmp/m192 bereitstellen.

```sh
python download.py /tmp/m193 /tmp/m192
```

Der lokale Neuaufbau aus dem Downloadcache reproduzierte alle drei Prüfsummen. Eine spätere Verfügbarkeit derselben API-Historie ist nicht garantiert.
