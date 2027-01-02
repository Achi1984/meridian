# NS04 · Runde BTC-Preismarken

**Versuch 1 verworfen.** [Vorabplan #3991](https://github.com/Achi1984/meridian/issues/3991) und [Register #3953](https://github.com/Achi1984/meridian/issues/3953). Das Ergebnis hängt in der Entwicklung an Einzelgewinnen. Die Grenze von 200 USDT realisiertem Rückgang wird in allen Fällen überschritten.

[Osler](https://www.newyorkfed.org/research/staff_reports/sr125.html) untersuchte die Häufung von Devisenorders an runden Marken. [Urquhart](https://doi.org/10.1016/j.econlet.2017.07.035) fand bei Bitcoin Preisballungen, aber kein signifikantes nachfolgendes Renditemuster. Unsere Hypothese einer über den ersten Folgetag hinausreichenden Nachfrage ist eine eigene Übertragung. Die Tagesdaten enthalten keine Stop-Orders. Abgleich mit #3539, #2365, #3953 und PR-Suche. Anders als #3566 ist die Grenze absolut, anders als #3978 wird kein Handelsfluss benötigt.

BTCUSDT Spot, [Tagesdaten](https://github.com/Achi1984/meridian/blob/0f2fed60cc76dbb564dc16966edb3d2295299af3/research/strategy-engine/integrated01/daily.csv) bytegleich übernommen. Von zwei UTC-Schlusskursen ausgehend zählt nur die höchste nach oben erreichte 500er-Grenze. Volle Tausender bilden den Kandidaten, die übrigen 500er die Kontrolle. Kauf am nächsten Schluss, Verkauf einen Schluss später. Modellpreise ohne Fillnachweis. Einmal 1.000 USDT je Fall, 24 Stunden, kein Hebel, Funding oder Wiederanlage. 10 bp Gebühr plus 1 bp Slippage je Umsatzseite, dreifach im Stress. Keine überlappenden Haltedauern. Getrennte Konten und Kostenfälle, keine Addition. Cash zu null.

| Ausstiegsdatum | bp/Seite | n voll/halb | Netto voll | Mittel voll/halb | ohne beste drei voll | Max. Rückgang voll |
|---|---:|---:|---:|---:|---:|---:|
| 2024–25 | 11 | 173/146 | 134,62 | 0,78 / −2,96 | −154,32 | 268,97 |
| 2024–25 | 33 | 173/146 | −627,72 | −3,63 / −7,36 | −902,81 | 698,51 |
| Jan–Nov 2026 | 11 | 70/62 | −212,72 | −3,04 / −3,34 | −404,15 | 266,95 |
| Jan–Nov 2026 | 33 | 70/62 | −520,59 | −7,44 / −7,74 | −698,38 | 565,89 |

Alle Beträge in USDT. Der Rückgang misst ausschließlich realisierte Ergebnisse ab null. Die Kontrolle bindet je Trade gleich lange Kapital, insgesamt unterschiedlich lange. Das Ergebnis belegt keinen kausalen Effekt. 2026 war bereits bekannt. Unbenutzte Daten, unabhängige Kursquelle und externe Bestätigung fehlen. Keine weitere Variante ohne neue Evidenz.

Python 3.12 im Modulordner. Die Zweitrechnung enumeriert Preisstufen und verwendet rationale Stückzahlen sowie spätere Tiefpunkte. Beide Ansätze stimmen für 451 Fälle in je zwei Kostenstufen und alle acht Kennzahlenreihen überein.

    python3 -B -m unittest
    python3 -B study.py | cmp - result.json
    git diff --exit-code -- trades.csv
