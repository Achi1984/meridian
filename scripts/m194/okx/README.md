# M19.29 · ALGO-USDT-SWAP auf OKX

Die [erste Seite der Kerzenhistorie](https://www.okx.com/api/v5/market/history-candles?instId=ALGO-USDT-SWAP&bar=15m&after=1609729200000&limit=300) reicht bis 01.01.2021 UTC. Das Skript ergänzt die geprüften [Reihen von #2619](../../m193/okx/README.md) rückwärts um 351 Seiten Viertelstunden und 26 [Fundingarchive](https://www.okx.com/historical-data). Jede Kerze ist abgeschlossen. 92 überlappende Fundingwerte im Januararchiv 2024 stimmen überein. Alle Uhrzeiten sind UTC.

| Datei | Beginn | Ende | Kerzen | belegte Fundingtermine | offene Termine |
|---|---|---|---:|---:|---:|
| ALGO_bars.json | 01.01.2021 | 20.12.2026 | 209.280 | 5.487 | 1.053 |
| ALGO.json | 26.02.2022 | 20.12.2026 | 168.864 | 5.277 | 0 |

2021 enthielt der offizielle Downloadkatalog bei der Prüfung am 26.12.2026 ausschließlich [September](https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/202109/ALGO-USDT-SWAP-fundingrates-2021-09.zip?v=1001) mit 90 Fundingterminen. Weitere Monatsdateien für 2021 waren nicht abrufbar. Die [Januardatei 2022](https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/202201/ALGO-USDT-SWAP-fundingrates-2022-01.zip?v=1001) beginnt am 16.01. um 16 Uhr. In der [Februardatei](https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/202202/ALGO-USDT-SWAP-fundingrates-2022-02.zip?v=1001) fehlt der 25.02. um 08 Uhr. Ein Tagesabruf und die [historische Funding-API](https://www.okx.com/api/v5/public/funding-rate-history?instId=ALGO-USDT-SWAP&after=1645833600000&limit=100) lieferten dafür keine Rate. Die erste volle Tagesgrenze nach der letzten Lücke ist der 26.02.2022. Fehlende Termine bleiben in der langen Datei offen. Geschäftsergebnisse ohne vollständige Fundingabdeckung sind vorläufig.

## Abgrenzung von Zeitstempeln

Vor 2024 wurden 2.014 Zeitstempel auf den nächsten nominalen Achtstundentermin gerundet. 2.012 lagen höchstens 23 Sekunden dahinter. Die beiden Ausnahmen im [Dezember 2022](https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/202212/ALGO-USDT-SWAP-fundingrates-2022-12.zip?v=1001) betreffen den 18.12. um 08:46:14 (Rate null, zugeordnet 08:00) und 18:54:05 (zugeordnet 16:00). ALGO_actual_times.json enthält die Zuordnung aller angepassten Termine vor 2024 zu den Originalzeitstempeln in Millisekunden. Für die neueren Reihen gelten die Hinweise in #2619.

Die separate Grenzprüfung für die 15-Minuten-Kaufdruckregel zählt auch modellierte Ausstiege bei fehlender Liquidität. Im gesamten Kerzenarchiv sind 86 Viertelstunden ohne Umsatz. Vom 01.01.2021 an fallen 16 offene Fundingtermine in 152 Long-Geschäfte. Der Long-Einstieg am 23.02.2021 um 10:45 hat einen modellierten Ausstieg um 14:45 ohne Umsatz. Die Ausführung ist unbelegt. Im vollständigen Abschnitt ab 26.02.2022 gibt es keine umsatzlose Ein- oder Ausstiegskerze für Long oder Short. Keine der beiden stark verspäteten Raten fällt in die nominalen Haltefenster. Kein Long-Ein- oder -Ausstieg fällt auf einen der vor 2024 gerundeten Termine. Bei Short sind drei Einstiege und drei Ausstiege betroffen. Die Rundung kann bei diesen Geschäften die Zuordnung der Fundingkosten ändern.

## Reproduktion

Vor dem 01.01.2027 in Wien mit Python 3.12, curl und NumPy. Die Datei ALGO.json aus #2619 muss im zweiten Verzeichnis, die beiden Binance-NPZ-Reihen im ersten Verzeichnis vorliegen. Die Ausgabe des Prüfers nennt Startzeit, Richtung, Abschlüsse, gerundete Einstiegs- und Ausstiegstermine vor 2024, Abschlüsse mit umsatzlosen Grenzen, außergewöhnlich verspätete Termine und fehlende Fundingtermine.

```sh
python download.py /tmp/m194 /tmp/m193
python check_slots.py /tmp/m194
```

Der lokale Neuaufbau aus dem Cache reproduzierte beide im Skript hinterlegten SHA-256-Prüfsummen.
