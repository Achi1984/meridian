# NS03 · Steigender Bitcoin-Kurs trotz aggressiver Nettoverkäufe

**Verworfen am 02.01.2027.** Nach 11 bp je Seite verlor die Regel im Mittel 2,39 USDT je Trade in der Entwicklung und 2,00 USDT in der getrennten Gegenprobe. Die Kontrolle verlor 1,77 bzw. 0,83 USDT. Beide Vergleiche sprechen gegen die Hypothese. Kein Nachoptimieren, keine Handelsfreigabe.

[Vorabplan #3976](https://github.com/Achi1984/meridian/issues/3976) · [Register #3953](https://github.com/Achi1984/meridian/issues/3953) · [Ergebnisse](result.json) · [Trades](trades.csv)

## Was die Daten zeigen können

Die [Diskussion über negatives Delta](https://www.reddit.com/r/OrderFlow_Trading/comments/1o7bxd0) deutet einen steigenden Kurs bei Verkaufsüberhang als mögliche passive Nachfrage. Die [BitMEX-Studie](https://doi.org/10.1007/s42521-019-00007-w) beschreibt einen zeitgleichen Zusammenhang von Handelsfluss und Preisänderung. Daraus folgt keine Prognose für Binance Spot. Die [Felddefinition der Börse](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market) erlaubt die Zuordnung aggressiven Volumens, aber keinen Nachweis eines bestimmten passiven Käufers.

Eigene Regel für BTCUSDT Spot je UTC-Tag. Von 00:00 bis einschließlich 11:59 muss der Kurs vom ersten Open zum letzten Close steigen. Delta ist die Summe aus zweimal dem von Käufern initiierten BTC-Volumen abzüglich des gesamten BTC-Volumens. Bei negativem Delta kauft NS03, bei positivem die separate Kontrolle. Sonst bleibt der jeweilige Arm in Cash zu null. Einstieg 12:01, Ausstieg 23:59 zum Minutenopen. Eine volle Minute Abstand nach Signalabschluss. Ungünstige Gegenprobe mit Einstiegshoch und Ausstiegstief der jeweiligen Minute. Keine echte Ausführung belegt.

## Ergebnisse in USDT

| Zeitraum | Fall | Netto NS03 | je Trade | Kontrolle je Trade | NS03 ohne Top 3 | NS03 max. Rückgang |
|---|---|---:|---:|---:|---:|---:|
| 2024–25 | 11 bp | −494,07 | −2,39 | −1,77 | −685,33 | 616,44 |
| 2024–25 | 33 bp | −1.404,78 | −6,79 | −6,18 | −1.582,41 | 1.432,89 |
| 2024–25 | ungünstig, 11 bp | −587,90 | −2,84 | −2,34 | −776,86 | 680,16 |
| 2026 | 11 bp | −125,98 | −2,00 | −0,83 | −251,10 | 194,66 |
| 2026 | 33 bp | −403,21 | −6,40 | −5,23 | −514,84 | 459,79 |
| 2026 | ungünstig, 11 bp | −161,25 | −2,56 | −1,37 | −283,76 | 227,68 |

207 gegen 191 Trades 2024–25 und 63 gegen 121 im bekannten Jahr 2026. Abweichende Häufigkeiten, daher Vergleich pro Trade. Cash und Kontrolle werden in allen sechs Zeilen verfehlt. Der Grenzwert von 200 USDT für den Rückgang wird nur 2026 bei 11 bp am Open eingehalten. Kosten beziehen sich auf den jeweiligen Umsatz auf beiden Seiten. Feste 1.000 USDT je Kauf ohne Wiederanlage. Summen und Rückgänge basieren auf abgeschlossenen Beiträgen und setzen ausreichend Kapital voraus. Kein Kontopfad mit Kapitalbegrenzung. Dieselben Signale in drei Szenarien, keine Addition.

## Abgrenzung und Datenstand

Ein Versuch, eine Regel, eine Kontrolle, keine technischen Fehlversuche im Marktlauf. Auf [main f7c168e](https://github.com/Achi1984/meridian/tree/f7c168e7d8b8d186d8ccb43f667399bca86d8b14/docs/strategy-lab) trial-register.json, historical-trial-ledger-20261015.json und [variants.csv](https://github.com/Achi1984/meridian/blob/f7c168e7d8b8d186d8ccb43f667399bca86d8b14/research/paper-inventory-2026-12-30/variants.csv) sowie [314 Einträge](https://github.com/Achi1984/meridian/blob/88a18b817ec044acdc64c3e9998fcd7d1c7d08e0/research/qt201-220/ranking.csv) und [85 Vergleiche](https://github.com/Achi1984/meridian/blob/61a32992d7721fa3434b85c7942636cfd39416da/scripts/m13/registry/registry.csv) geprüft. Register unvollständig. Suche nach Absorption, CVD, Divergenz, Taker und Order Flow. Keine exakte Dublette gefunden. #329/#465 vergleichen mehrere Futures über Wochen, #3934 beobachtet sinkendes Wochenvolumen, #3566 prüft Ausbrüche. Für NS03 entscheidet die Gegenläufigkeit von Preis und aggressivem Handelsvolumen innerhalb eines Markts. NS01 bleibt gesperrt.

Der vorab fixierte Zeitraum beginnt mit dem ersten vollen Kalenderjahr nach der [Archivstörung #3958](https://github.com/Achi1984/meridian/pull/3958). 1.096 vollständige Tage, 1.578.240 Minuten. Bekannte Daten, keine unabhängige Marktbestätigung. Keine Änderung der Top 10. Erneute Prüfung nur mit neuer Evidenz.

## Offline wiederholen

Die 66 in [sources.json](sources.json) verzeichneten [Monatsarchive](https://data.binance.vision/?prefix=data/spot/monthly/klines/BTCUSDT/1m/) Januar 2024 bis November 2026 und [Tagesarchive](https://data.binance.vision/?prefix=data/spot/daily/klines/BTCUSDT/1m/) Dezember 2026 in cache/ bereitstellen. Dateinamen BTCUSDT-1m-DATUM.zip. [Zeitformat](https://github.com/binance/binance-public-data#spot) ab 2025 in Mikrosekunden. Python 3.12, Bash, unzip, awk mit strftime.

```sh
set -eu
python3 -m unittest -v
bash independent.sh cache > reference.csv
python3 study.py cache reference.csv > repeat.json
cmp repeat.json result.json
git diff --exit-code -- trades.csv
```

Die unabhängige Shell-Rechnung liest dieselben ZIPs mit UTC-Zeit und ganzzahligen Satoshis. Sie prüft 1.096 Tageszuordnungen und 1.746 Nettowerte über Stückzahl und Verkaufserlös gegen die Dezimalrechnung. Maximaler Rückgang zusätzlich durch Vergleich aller Zwischenstände mit dem jeweiligen späteren Tief. Neun Tests und bytegleiche Wiederholung.
