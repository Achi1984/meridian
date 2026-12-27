# RE141–150 · Was bringt die Liquiditätsreserve?

[Vorabplan #2904](https://github.com/Achi1984/meridian/issues/2904) · [51 Modelle](combined.csv) · [104 Einmalanlagen](scores.csv) · [Monatsziele](targets.csv) · [40 Sparpläne](savings.csv) · [Europa](europe.csv) · [Krisen](crisis.csv) · [Blocksimulation](bootstrap.csv)

**Entscheidung** RE134 bleibt die defensive Kontrolle. RE141 führt nach dem niedrigsten Calmar der acht Fälle, setzt aber die volle modellierte Verzinsung voraus. Für RE146 lohnt sich ein separater Vergleich der BTC-Regeln. Bei dieser Variante ändern sich der Kaufmechanismus und der Übertrag gleichzeitig. Keines der 51 Modelle erfüllt die drei Ziele in allen acht Fällen. Keine Aktivierung.

## RE141–145 · Priorisierte Versuche

Je 1.000 USD Start, Basiskosten und erster Ausführungstermin. Rendite geometrisch pro Jahr, nach modellierten Handelskosten und vor Steuern. Rückgang ab dem bisherigen Hoch einschließlich Startwert. Die letzte Spalte zeigt den kleinsten Quotienten aus Jahresrendite und maximalem Rückgang über alle Kombinationen.

| Regel | 2015–19 p. a. | Rückgang | 2020–Nov. 2026 p. a. | Rückgang | Min. Calmar |
|---|---:|---:|---:|---:|---:|
| RE134 bisher |8,44 %|6,64 %|9,59 %|10,02 %|0,896|
| RE141 voller Referenzzins |8,58 %|6,64 %|9,77 %|10,00 %|0,915|
| RE142 US-Kurzläufer SHY |8,47 %|6,79 %|8,92 %|12,60 %|0,621|
| RE143 zusätzliche Goldreserve |8,87 %|11,68 %|11,08 %|16,93 %|0,614|
| RE126 Korrelationsfilter |9,25 %|7,67 %|10,32 %|11,84 %|0,795|
| RE144 Abschlag aus Vormonaten |8,42 %|9,01 %|10,33 %|11,84 %|0,709|
| RE146 gestufter Kern mit BTC-Übertrag |8,81 %|6,65 %|10,23 %|11,37 %|0,848|
| RE147 Volatilitätssteuerung |8,79 %|9,58 %|8,55 %|11,34 %|0,642|

Die [Grundregeln](../re131140/README.md) teilen 950 USD auf das ETF-Konto und 50 USD auf eine BTC-Reserve auf. Die RE134-Quote reduziert RE103 um 25 Prozentpunkte, mindestens bleiben 25 %. Die Quote verteilt sich gleichmäßig auf SPY, QQQ und GLD. Umschichtung bei Quotenwechsel und jährlich. RE141–143 ändern nur die Anlage des Rests im ETF-Konto.

- **RE141** verwendet den um zwei US-Handelstage verzögerten DGS3MO ohne den bisherigen Abschlag von 0,50 Prozentpunkten. Untergrenze null, linear ACT/365. Für das BTC-Cash bleibt der Abschlag bestehen. Im jüngeren Basisfall steigt der Endwert um 20,93 USD, davon 16,54 USD mehr gutgeschriebene Zinsen. Bei null Zinsen im ETF-Konto fällt die Jahresrendite auf 8,49 %. Die volle Gutschrift ist eine Sensitivitätsannahme ohne verifiziertes Brokerangebot.
- **RE142** investiert die gesamte Reserve in SHY. Der maximale Rückgang liegt in allen acht Fällen über RE134. Im Jahr 2022 verliert RE142 9,78 % gegenüber 6,51 % bei RE134.
- **RE143** investiert die Hälfte der Reserve zusätzlich in GLD. In allen acht Vergleichen steigen Gewinn und Rückgang. Der höchste Rückgang erreicht 17,60 %.
- **RE144** zieht von der RE103-Quote die bisherige mittlere Differenz zwischen RE103 und RE126 ab, mindestens bleiben 25 %. Beginn jeweils ohne Abschlag. Die mittleren monatlichen Zielquoten betragen früh 67,10 % gegenüber 66,25 % und spät 68,23 % gegenüber 64,76 %. Die Kapitalbindung ist also nur näherungsweise vergleichbar. Die laufende Anpassung führt spät zu 234 statt 138 ETF-Orders, Kosten von 88,49 statt 54,70 USD und insgesamt nur 0,32 USD mehr Gewinn. Der Mindest-Calmar fällt niedriger aus. Das isoliert den Effekt des Signalzeitpunkts nicht vollständig.
- **RE145** übernimmt den Sparplan aus RE132. Ab dem zweiten Monat fließen am ersten US-Handelstag jeweils 100 USD vor Ausführung in das ETF-Konto. Ohne Umschichtung wird nur der Beitrag gemäß aktueller Quote investiert. Zeitgewichteter Tagesfaktor gleich Schlusswert geteilt durch Vortageswert plus Einzahlung im Nenner.

| 2020–November 2026, 9.200 USD eingezahlt | Endwert USD | Gewinn USD | Zeitgewichtet p. a. | Rückgang |
|---|---:|---:|---:|---:|
| RE134 |13.468,15|4.268,15|9,43 %|10,09 %|
| RE126 |14.147,78|4.947,78|10,34 %|11,95 %|
| RE103 |14.388,25|5.188,25|11,50 %|13,38 %|
| RE81 jährlich |16.919,78|7.719,78|15,58 %|23,24 %|
| Halten |16.415,79|7.215,79|14,91 %|24,68 %|

## RE146–148 · Ergänzende Vergleiche

RE146 kombiniert den ETF-Kern von RE134 mit dem einmaligen BTC-Kauf von RE124. Tägliche Abschöpfung über 50 USD oder 5 % des Gesamtvermögens, jährlicher interner Übertrag der verfügbaren Reserve inklusive Zinsen. Im jüngeren Basisfall wurden 148,38 USD übertragen. Gegenüber RE134 stieg der Gewinn um 77,16 USD. In acht Fällen mehr Gewinn, in sieben höherer Rückgang. Der BTC-Erstkauf folgt wie bei RE124 dem ersten Tageswert, auch bei verzögertem ETF-Start.

RE147 multipliziert die RE103-Quote mit dem kleineren Wert aus eins und 10 % geteilt durch die annualisierte Volatilität. Verwendet werden 63 abgeschlossene Tagesrenditen des täglich gleichgewichteten ETF-Korbs, Stichprobenstandardabweichung mal Wurzel aus 252. Ohne Hebel. Weniger Gewinn und geringerer Rückgang als RE103 in allen acht Fällen.

RE148 ersetzt im RE134-Konto SPY, QQQ und GLD durch SXR8.DE, SXRV.DE und [Xetra-Gold](https://www.xetra-gold.com/in-gold-investieren/stammdaten/). Letzteres ist eine Inhaberschuldverschreibung. US-Signale, USD-Cash, BTC und Kosten bleiben identisch. Nur gemeinsame Tage mit positiven Preisen und gemeldetem positivem Xetra-Volumen zählen. Pro Zeitraum fallen 29 US-Tage weg. Das ist eine rückblickende Auswahl vollständiger Markttage, keine handelbare Volumenprognose. Für beide Seiten gilt die erste bzw. zweite gemeinsame Eröffnung im Monat. Xetra-Kurse werden zur Eröffnung mit dem vorigen US-Tageswechselkurs und zum Schluss mit dem aktuellen DEXUSEU in USD bewertet. Anschließend wird die gesamte Reihe in EUR auf 1.000 Einheiten normiert.

| Zeitraum | Gemeinsame Tage | US p. a. in EUR | Rückgang | Xetra p. a. in EUR | Rückgang |
|---|---:|---:|---:|---:|---:|
| 2015–19 |1.229|10,05 %|12,85 %|9,74 %|12,63 %|
| 2020–Nov. 2026 |1.708|10,08 %|12,54 %|10,03 %|12,27 %|

Abweichende Börsenzeiten, angenäherte Wechselkurse, Bruchstücke und fehlende produktspezifische Ausführungs-, Depot-, Wechselkosten und Steuern begrenzen die Aussage. Die Differenz von 5,80 EUR im jüngeren Basisfall ist keine belastbare Entscheidung für einen Handelsplatz.

## RE149–150 · Prüfungen

- Zwei getrennte Zeiträume, erste oder zweite Eröffnung, Basis und doppelte Kosten. Basis je ETF-Order 0,35 USD plus 0,03 %, BTC 0,10 % je Umsatz. ETF- und BTC-Kurse sind zeitversetzt. Die Bewertungsreihe verwendet US-Handelstage. Ziele je Fall mindestens 12 % jährlich, unter 15 % Rückgang und positiver Gewinn nach Abzug der fünf besten positiven Wochenbeiträge in USD. RE141 erreicht bei doppelten Kosten und zweitem Termin spät 9,38 % p. a. und 8,96 % Rückgang. RE146 erreicht 9,82 % und 10,30 %.
- Krisenfenster erstes Quartal 2020 ab Startwert und 2022 ab letztem Schluss 2021. Je Basisfall 10.000 simulierte Jahre mit den RE119-Ziehungen aus zwölf Blöcken zu 21 Handelstagen. Mindestens 15 % Rückgang bei 1,03 % der jüngeren Ziehungen für RE141, 1,05 % für RE134 und 2,16 % für RE146. Keine Prognose. Mehrfach verwendete Historie, kein unabhängiger Zukunftstest.
- 45 bisherige Modelle, davon sechs neu gerechnet, dazu sechs Varianten. Alle 48 Einmalanlage-Kontrollen und 32 bisherigen Sparplan-Endwerte stimmen innerhalb der Toleranzen mit RE140 überein. Das unverzinste Szenario, die EUR-Vergleiche und Sparpläne sind außerhalb der Rangliste.
- Referenzen aus Copilot #2912, #2913, #2914 und Claude #2909. 59.396 Zinsberechnungen, 488 Gewichtungen, jeweils 143 Monatswerte für RE144 und RE147. Die Referenzen prüfen Teilrechnungen, keine vollständige externe Marktdatenprüfung. Acht eigene und 21 Referenztests bestanden. Sieben Tabellen bei Wiederholung bytegleich.

## Reproduktion

Python 3.11+, numpy, pandas, pyarrow. Im Ordner research/re141150 entweder vorhandene RE140-Daten verlinken oder die fehlenden Daten mit prepare.py laden. Die drei Xetra-Reihen kommen aus Yahoo Finance. Die Preisdaten enden am 30. November 2026. Abweichende Prüfsummen etwa durch Datenrevisionen brechen die Auswertung ab. 2027 bleibt gesperrt.

```sh
python prepare.py
python replay.py
python -m unittest -q test_main
```

Für verify.py die vier Module scale.py, income.py, weights.py und matched.py aus den Referenzen auf PYTHONPATH legen. Der Vergleich schreibt in ein temporäres Verzeichnis. Die gespeicherten Tabellen bleiben unverändert.
