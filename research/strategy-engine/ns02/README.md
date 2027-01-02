# NS02 · Bitcoin zum Monatswechsel

**Verworfen am 02.01.2027.** Die feste Monatswechselregel liefert in beiden Abschnitten bei Basis- und Stresskosten Verluste. Sowohl Cash als auch das um zwei Wochen versetzte Kontrollfenster schneiden besser ab. Keine Anpassung der Tage oder Haltedauer, keine Handelsfreigabe. Die Top 10 bleiben unverändert.

[Vorabplan #3971](https://github.com/Achi1984/meridian/issues/3971) · [Register #3953](https://github.com/Achi1984/meridian/issues/3953) · [Protokoll #3946](https://github.com/Achi1984/meridian/issues/3946) · [Resultate](result.json) · [Einzelbeiträge](trades.csv)

## Hypothese und Methode

Die Studie [Turn-of-the-month effect in cryptocurrencies](https://doi.org/10.1108/MF-02-2022-0084) untersuchte Daten bis August 2021. NS02 prüft eine eigene UTC-Regel. Eine vorab bekannte Monatsgrenze könnte wiederkehrende Nachfrage bündeln. Die Regel enthält keine Schätzung und keinen Signalfilter.

Für jeden Zielmonat von Februar 2022 bis Dezember 2026 kauft das Modell am letzten Kalendertag des Vormonats um 00 Uhr UTC BTCUSDT Spot auf Binance und verkauft am 4. um 00 Uhr UTC. Die Kontrolle wiederholt die 96 Stunden genau 14 Tage später mit denselben Wochentagen. Jeder Trade hat ein fixes Nominal von 1.000 USDT, keine Wiederanlage, keine Kreditaufnahme. Die Summen sind Beiträge mit konstantem Nominal und setzen für jeden Trade ausreichendes Kapital voraus. Kein simulierter Kontoverlauf mit begrenztem Restkapital. Ein- und Ausstieg verwenden Minutenopens und belasten beide Umsätze mit je 11 bzw. 33 Basispunkten. Kein Nachweis realer Ausführungen. Cash erzielt null.

| Abschnitt | n | Kosten je Seite | Monatswechsel | Kontrolle | Differenz | Ohne drei beste | Rückgang |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2022–25 | 47 | 11 bp | −281,61 | +104,42 | −386,03 | −528,15 | 534,60 |
| 2022–25 | 47 | 33 bp | −488,02 | −102,84 | −385,18 | −720,80 | 678,78 |
| 2026 | 12 | 11 bp | −197,76 | −84,58 | −113,19 | −313,21 | 219,75 |
| 2026 | 12 | 33 bp | −250,19 | −137,25 | −112,94 | −352,16 | 267,72 |

Alle Beträge in USDT. Der maximale Rückgang erfasst nur abgeschlossene Geschäfte des Monatswechsels je Abschnitt. Für die Konzentrationsprüfung entfallen die drei höchsten Beiträge im jeweiligen Abschnitt. 2022–25 sind Entwicklungsdaten und 2026 ist eine bekannte Gegenprobe. Die zwei Kostenpfade zählen als Sensitivität derselben Regel. Keine unabhängige Bestätigung. Erster registrierter Versuch dieser Familie in NS, eine Regel, eine Kontrolle, keine Variantenwahl, keine technischen Fehlversuche im Marktlauf.

## Daten und Prüfung

Vor der Marktwertung wurden die früheren PRs und Register auf Monatswechsel, Monatsanfang, month-end und turn-of-the-month geprüft. Keine identische Regel im geprüften Umfang. Die Register auf main f7c168e (trial-register.json, historical-trial-ledger-20261015.json und variants.csv) sind unvollständig. Der Prüfplan gilt nur für NS02. Der Binance-Ausfall vom 24.03.2023 liegt außerhalb aller vorab festgelegten Fenster. NS01 bleibt gesperrt.

77 ZIP-Dateien mit den in [#3958](https://github.com/Achi1984/meridian/pull/3958) belegten Prüfsummen. Die Hauptrechnung prüft alle 118 disjunkten Fenster einschließlich Ausstiegsminute. 679.798 erwartete Minuten, keine fehlenden, doppelten oder unregelmäßigen Zeitstempel in diesen Fenstern. Unabhängige Berechnung mit anderer Kalender- und Gebührenlogik und eigenen OHLCV-Kontrollen. Alle 236 Nettowerte stimmen auf 0,00000001 USDT überein. Sieben Tests bestanden, zweiter Lauf bytegleich. Die Gegenrechnung verwendet dieselben Marktdaten.

Python 3.12, nur Standardbibliothek. Die in sources.json verzeichneten [Monatsarchive](https://data.binance.vision/?prefix=data/spot/monthly/klines/BTCUSDT/1m/) bis November 2026 und [Tagesarchive](https://data.binance.vision/?prefix=data/spot/daily/klines/BTCUSDT/1m/) für den 1.–18. Dezember 2026 samt .CHECKSUM aus #3958 lokal in cache/ bereitstellen. Dateien heißen BTCUSDT-1m- mit dem jeweiligen Datum und der Endung .zip.

```sh
set -eu
python3 -m unittest -v
python3 independent.py cache > repeat.csv
cmp repeat.csv ref.csv
python3 study.py cache repeat.csv > repeat.json
cmp repeat.json result.json
git diff --exit-code -- trades.csv
```
