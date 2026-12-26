# M19.51–52 · Käuferanteil und nachlassender Verkaufsdruck

Aus den [Binance-Minuten von M19.29](../m194/binance.py) werden je Signal ausschließlich abgeschlossene Minuten ab dem ersten möglichen OKX-Einstieg gezählt. Der Anteil aggressiver Käufer ist das gesamte von Käufern initiierte ALGO-Volumen dividiert durch das gesamte ALGO-Volumen des Fensters. Exakt 50 % gelten als neutral. Für den nachlassenden Verkaufsdruck zählt die Menge aggressiv verkaufter ALGO am USDT-Perpetual in den letzten fünf Minuten. Sie muss strikt kleiner als in den fünf Minuten davor sein. Das kann auch an allgemein sinkendem Umsatz liegen. Der Indikator misst weder offene Verkaufsorders noch Liquidationen.

| Minuten ab Signal | Signale | Spot über 50 % | Perpetual über 50 % | Verkaufsmenge fällt |
|---:|---:|---:|---:|---:|
| 10 | 123 | 43 | 61 | 66 |
| 15 | 123 | 49 | 57 | 75 |
| 20 | 123 | 51 | 58 | 51 |
| 30 | 123 | 49 | 53 | 68 |

Alle 492 Fenster je Markt hatten positiven Gesamtumsatz. Von 3.690 Minutenbeobachtungen je Markt enthielten 35 am Spotmarkt und keine am Perpetual null Umsatz. Für alle 35 waren die Originalkerzen vollständig und meldeten null Trades. Die Prüfung umfasst Prüfsummen, Zeitraster, fehlende Minuten und den Abgleich von Nullumsätzen mit den Binance-Archivdateien. Überlappende Fenster können dieselbe Minute enthalten. Die Häufigkeiten allein belegen keinen wirtschaftlichen Vorteil.

Aus diesem Verzeichnis mit dem M19.29-Cache einschließlich der ZIP-Archive ausführen.

```sh
python -B flow.py /tmp/m194
python -B -m unittest test_flow -q
```
