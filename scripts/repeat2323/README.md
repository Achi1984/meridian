# Wiederholt sich ein Vorteil beim selben Coin?

[Vorabplan #2323](https://github.com/Achi1984/meridian/issues/2323) · [Datenbasis und Einstiegsregel](https://github.com/Achi1984/meridian/blob/f248003ec4441bb2dc5bd3af7ee2534b3ce41a3a/scripts/edge/README.md)

**Kein Kandidat.** Frühere Gewinner schneiden pro Handel in beiden Blöcken schlechter ab als Coins mit mindestens zwei Signalen und bisher nicht positivem Mittel. Früh −0,0341 gegenüber −0,0176 USDT, spät −0,0200 gegenüber −0,0002. Die Historie eines Symbols ist kein verlässliches Kaufsignal. Keine Aussage über die laufenden OKX-Konten.

## Simulation auf Binance USD-M

1.000 USDT je Block, 10 je Signal ohne Wiederanlage. Beträge in USDT. Kontrolle ist der nachträglich auf dieselbe Anzahl von 10-USDT-Einsätzen skalierte Top-100-Durchschnitt je Fenster. Keine handelbare Regel, keine Anpassung der tatsächlichen Zeit im Markt.

|Zeitraum und Auswahl|Trades|Netto|Kontrolle|DD %|2×|Ohne fünf|Beides|Positive Fenster|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|2022–23 alle|608|−16,66|−16,66|1,92|−25,16|−20,74|−29,17|1/8|
|Nur ALGO|4|+0,14|−0,04|0,03|+0,08|–|–|1/8|
|Frühere Gewinner|114|−3,88|−2,84|0,46|−5,48|−6,19|−7,72|1/8|
|Gewinner mit Merkmalen|95|−2,67|−2,39|0,33|−4,00|−4,64|−5,90|1/8|
|2024–26 alle|1.091|−29,37|−29,37|4,64|−44,63|−41,58|−56,77|4/12|
|Nur ALGO|4|−0,06|+0,10|0,06|−0,12|–|–|2/12|
|Frühere Gewinner|266|−5,33|−7,28|0,97|−9,06|−9,68|−13,33|5/12|
|Gewinner mit Merkmalen|174|−3,24|−3,97|0,70|−5,67|−6,71|−9,07|5/12|

[Alle Varianten](results.csv) einschließlich nur Historie und nur Merkmale · [Gruppen](groups.csv) · [Ausgewählte Signale](selection.csv)

## Was unterscheidet die Signale?

* 24 Stunden stärker als BTC vermindert die mittleren Verluste in beiden Blöcken. Die 50 umsatzstärksten Kontrakte verlieren je Trade mehr als die übrigen. Umsatz ist nur ein Näherungswert für Liquidität.
* Hohes Volumen und steigendes Open Interest wechseln jeweils die Richtung ihres Zusammenhangs. Positive Beschleunigung der letzten Kerzenrendite kommt nur vier bzw. neun Mal vor.
* Nur der spätere BTC-Seitwärtsmarkt ist unter den sechs Marktphasen positiv. +6,31 sinkt bei doppelten Ausführungskosten auf −0,18 und kombiniert auf −8,66. Keine nachträgliche Auswahl.

## Reproduktion und Grenzen

Python 3.12 im Verzeichnis scripts/repeat2323. Zuerst python -m unittest discover -v, dann python repeat.py. Die 20 CSV enthalten die auswertbaren Signale aus #2322 samt p0 bis p16 (Netto-Liquidationswert relativ zum Einsatz in USDT, 15-Minuten-Abstand). Zur optionalen Neuerstellung python freeze.py PFAD_ZU_SCRIPTS_EDGE am oben verlinkten Commit mit dessen acht Archiven. Der Test selbst benötigt keine externen Artefakte.

Jeweils 3.–9. Januar, April, Juli und Oktober, erster Einstieg je Kontrakt, 240 Minuten Haltedauer. 252 Plätze ohne Signal, 49 Datenlücken ohne Ersatz. Bekannte Stichprobe mit gleichzeitigen Einstiegen, keine unabhängige Validierung. Auswahl nur mit vorherigen Quartalen, einschließlich älterer Daten beim Wechsel 2024. Mindestens zwei frühere Signale mit insgesamt positivem Netto. Zusatzfilter mindestens drei von fünf Kriterien vor Einstieg nach #2323. Keine geänderten Signale im Stress. Funding bleibt unverändert, Gebühren und Slippage zusammen 7 bzw. 14 Basispunkte je Seite. Je Kostenstufe separat die fünf besten Trades entfernen. Maximaler Rückgang innerhalb jedes Blocks aus synchronen Viertelstunden, keine Intrabar-Extrema. Für ALGO zu wenige Signale für den Ausschlusstest. 2027 unberührt.
