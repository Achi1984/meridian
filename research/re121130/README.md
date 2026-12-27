# RE121–130 · Weniger umschichten, Risiken begrenzen und Sparraten vergleichen

[Vorabplan #2868](https://github.com/Achi1984/meridian/issues/2868) · [41 Modelle](combined.csv) · [Rang dieser Runde](rank.csv) · [96 Einmalanlagen](scores.csv) · [32 Sparpläne](savings.csv) · [Monatssignale](signals.csv) · [Ereignisse](events.csv) · [Blockstresstest](bootstrap.csv)

**Paperauswahl für einen späteren Vergleich** – RE126 als defensiver Kandidat, RE103 als bisherige Kontrolle und RE121 zur Messung tatsächlicher Orderkosten. RE124 ist ein offensiver Vergleich mit deutlich höherem Rückgang. Keine Aktivierung. Keines der 41 Modelle erreicht alle drei Ziele in sämtlichen Fällen.

## Ergebnisse ohne weitere Einzahlungen

Je 1.000 USD pro unabhängigem Start. Basiskosten und erste Eröffnung. Rendite geometrisch pro Jahr nach modellierten Handelskosten vor Steuern. Rückgang aus Schlusswerten der US-Handelstage einschließlich Startkapital. Letzte Spalte über alle acht Kombinationen aus Zeitraum, Kosten und Ausführung.

| Regel | 2015–19 p. a. | Rückgang | 2020–Nov. 2026 p. a. | Rückgang | Min. Calmar |
|---|---:|---:|---:|---:|---:|
| RE103 BTC-Trend |9,18 %|9,96 %|11,44 %|13,32 %|0,759|
| RE102 Marktbreite |9,57 %|8,43 %|10,81 %|13,40 %|0,715|
| RE121 Trend mit Band |9,23 %|9,96 %|11,46 %|13,25 %|0,769|
| RE122 Marktbreite mit Band |9,61 %|8,43 %|10,83 %|13,33 %|0,724|
| RE123 gestufter Kern |9,08 %|8,77 %|11,64 %|14,05 %|0,747|
| RE124 Übertrag in ETFs |13,71 %|13,78 %|16,86 %|24,05 %|0,695|
| RE125 Marktbreite und BTC-Trend |9,42 %|8,72 %|10,46 %|12,79 %|0,716|
| RE126 Korrelationsfilter |9,25 %|7,67 %|10,32 %|11,84 %|0,795|
| RE127 Handelspause |9,18 %|9,96 %|11,04 %|12,71 %|0,530|

### RE121–125 · Kosten und BTC

- Die [bisherigen Regeln](../re111120/README.md) teilen 950 USD auf den ETF-Teil und 50 USD auf eine BTC-Reserve auf. Die ETF-Zielquote wird gleichmäßig auf SPY, QQQ und GLD verteilt. RE121 und RE122 führen jede Änderung der Quote aus. Bei unveränderter Quote lösen erst fünf Prozentpunkte Abweichung eines ETF vom Zielgewicht im ETF-Konto einen Ausgleich aus. Monatsendentscheidung vor der Ausführung, kein automatisches Januar-Rebalancing.
- Beide schlagen ihre Kontrollen in allen acht Nettovergleichen, aber im späten Basisfall nur um 2,32 bzw. 2,29 USD. Der Vorteil entspricht jeweils drei eingesparten ETF-Orders und etwas anderer Kursentwicklung. Die Kostenersparnis allein beträgt rund 1,03 USD. Der wesentlich größere Effekt aus RE118 überträgt sich nicht.
- RE123 ersetzt beim RE88-Ansatz die dauerhaft investierten Drittel durch RE85. Bei RE123 und RE124 gibt es wie bei RE88 nur einen BTC-Erstkauf. Über 50 USD oder 5 % des Gesamtvermögens wird zum Tageswert abgeschöpft. RE124 überträgt bereits verfügbares Cash samt Zinsen bei der jährlichen ETF-Umschichtung. Die Überträge von 148,38 USD im späten Basisfall sind interne Bewegungen. RE124 verdient 104,18 USD mehr als RE88. In allen acht Vergleichen sind Gewinn und maximaler Rückgang höher.
- RE125 aktiviert das BTC-Ziel von RE102 nur bei positivem BTC-Trend aus RE103. Weniger Gewinn in acht Fällen, geringerer Rückgang nur in vier.

### RE126–127 · Verlustschutz

- RE126 berechnet für SPY, QQQ und GLD den Mittelwert der drei paarweisen Pearson-Korrelationen täglicher Gesamtrenditen. Liegt der 63-Tage-Wert am Monatsende über dem 252-Tage-Wert, sinkt der ETF-Anteil gegenüber RE103 um 25 Prozentpunkte, mindestens auf 25 %. Der BTC-Trend bleibt unverändert. Ohne Zusatzsignal gilt wieder die reguläre Quote. Der größte Rückgang sinkt in jedem der acht Vergleiche, der Gewinn steigt nur in zwei. Ob der Filter mehr leistet als eine generell kleinere Position, ist offen.
- RE127 beobachtet das Gesamtkonto bei US-Handelsschluss. Ab 10 % Rückgang vom Hoch verkauft es zum nächsten bzw. übernächsten Handelstermin und bleibt 21 Handelstage in Cash. Beim Wiedereinstieg gelten die aktuelle Quote und eine neue Hochwassermarke. Die ausgewiesene Gesamtreihe setzt den Drawdown dabei nicht zurück. Unter Ausführungsverzug und wiederholten Verlusten erreicht der Rückgang bis zu 17,87 %. Der Schwellenwert ist keine Verlustgarantie. Ereigniswerte zur Ausführung sind Modellbewertungen mit ETF-Eröffnung und BTC-Tageswert, keine synchronen Fills.

## RE128–129 · Sparen

Je Konto 1.000 USD Start, ab dem zweiten Monat 100 USD zu Monatsbeginn. Im späten Zeitraum 82 Raten, insgesamt 9.200 USD. Ohne externen Zufluss bleibt der Vergleich in scores.csv. Beiträge fließen ausschließlich ins ETF-Konto. Ohne vollständige Umschichtung wird nur der frische Betrag entsprechend der ETF-Quote angelegt. Bei hold wird jeweils zu gleichen Dritteln gekauft, bei RE81 zusätzlich jährlich ausgeglichen. Der erste Termin pro Monat ist der Einzahlungstag, auch bei verzögerter Ausführung. Die Zeitgewichtung teilt den Tagesschlusswert durch Vortageswert plus externe Einzahlung. Auch der Rückgang bezieht sich auf diesen Index.

| 2020–November 2026, Basis | Endwert USD | Gewinn USD | Zeitgewichtet p. a. | Rückgang |
|---|---:|---:|---:|---:|
| RE81 jährlich |16.919,78|7.719,78|15,58 %|23,24 %|
| Passiv nachkaufen |16.415,79|7.215,79|14,91 %|24,68 %|
| RE121 |14.391,13|5.191,13|11,50 %|13,38 %|
| RE103 |14.388,25|5.188,25|11,50 %|13,38 %|

Bei den 59 Raten von 2015–19 liegt passives Nachkaufen mit 9.915,16 USD vor RE81 mit 9.845,96 USD. RE126 und RE124 gehörten nicht zum vorab festgelegten Sparplantest.

## RE130 · Belastungsprüfung

Zwei Perioden × normale und doppelte Kosten × erste und zweite Ausführung. ETFs 0,03 % plus 0,35 USD je Order und BTC 0,10 % proportional im Basisfall. Bei RE88, RE123 und RE124 bleibt wie bisher der einmalige BTC-Kauf am ersten Tageswert, der Verzug betrifft dort die ETF-Ausführung. Bei den übrigen BTC-Varianten verschiebt sich auch der monatliche BTC-Handel. Verkauf zum Periodenende. Zinsen wie RE77, Bruchteile, kein Hebel. Keine Steuern oder Währungsumrechnung. Tagesendgrenzen schützen nicht vor Intraday- oder Wochenendverlusten.

Rang nach dem geringsten Calmar (annualisierte Rendite geteilt durch maximalen Rückgang). Ziel je Fall mindestens 12 % p. a., unter 15 % Rückgang und positives Netto nach Abzug der fünf besten positiven Bewertungswochen als feste USD-Beiträge. combined.csv kombiniert die 29 unveränderten Modelle aus RE120 mit fünf erneut geprüften Kontrollen und sieben neuen Varianten. Die passive Kontrolle nutzt für den verzögerten Erstkauf den RE81–90-Vergleich. Die ältere RE120-Haltekontrolle beginnt immer am ersten Termin. Die übrigen vier Kontrollen entsprechen RE120. Alle 40 Kontrollfälle geprüft.

Mit den RE119-Blockfolgen je Zeitraum 10.000 simulierte Jahre aus zwölf zusammenhängenden 21-Tage-Blöcken je Modell, Startwert 111120, Basisfälle. Ab 2020 fallen 3,30 % der Stichproben bei RE126 mindestens 15 % vom Hoch gegenüber 6,13 % bei RE103 und 29,43 % bei RE124. Das 95. Perzentil der Rückgänge liegt bei 14,16 %, 15,58 % und 25,18 %. Die Simulation zieht bereits abgerechnete Renditen. Sie kann mehrjährige Zusammenhänge nicht bewahren und sagt keine künftigen Wahrscheinlichkeiten voraus. Die Historie wurde mehrfach ausgewertet. Der reservierte Zukunftszeitraum bleibt unangetastet.

## Reproduktion

Python 3.11+, numpy, pandas und pyarrow in research/re121130. Das Einlesen erfolgt mit den geprüften Datenquellen von RE111. Die zugehörigen Abrufe für BTC, FX und ETFs werden bei fehlendem Cache automatisch ausgeführt. Revisionen können die Prüfsummen ändern.

```sh
cp ../re7680/rates.csv .
curl -fsSL https://github.com/Johnbrick123/sp500-data/releases/download/snapshot-2026-12/prices.parquet -o prices.parquet
curl -fsSL https://raw.githubusercontent.com/coinmetrics/data/f1a36afb962731c387bb03982758ab0103063da5/csv/btc.csv -o btc.csv
python experiment121.py
python -m unittest -q test_main
```

Optional für verify.py die Referenzmodule band (#2875), filter125 (#2873), corr (#2874) und flows (Claude #2871) auf PYTHONPATH legen. Geprüft wurden 1.716 Bandentscheidungen, 143 BTC-Ziele, 286 Korrelationswerte und 47.920 Tageswerte der Sparpläne. Alle sieben Ergebnistabellen waren bei Wiederholung bytegleich.
