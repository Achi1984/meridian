# RE131–140 · Wie viel bringt das Korrelationssignal?

[Vorabplan #2884](https://github.com/Achi1984/meridian/issues/2884) · [45 Modelle](combined.csv) · [96 Einzelkonten](scores.csv) · [32 Sparpläne](savings.csv) · [Monatsziele](targets.csv) · [Überträge und Pausen](events.csv)

**Ergebnis** RE134 reduzierte den maximalen Rückgang in allen acht Vergleichen mit RE126 und erzielte in allen acht weniger Gewinn. Beim Verhältnis von Jahresrendite zu maximalem Rückgang (Calmar) gewann RE134 sieben Vergleiche. Im schwächsten Fall lag der Wert bei 0,896 gegenüber 0,795. Damit liegt RE134 in der Gesamtrangliste vorn. Die durchschnittliche monatliche ETF-Zielquote im jüngeren Zeitraum betrug 55,42 % bei RE134 und 64,76 % bei RE126. Wegen des unterschiedlichen Kapitaleinsatzes lässt sich daraus kein isolierter Vorteil des Signalzeitpunkts ableiten.

Keines der 45 Modelle erreicht in allen acht Fällen mindestens 12 % p. a., weniger als 15 % Rückgang und positiven Gewinn ohne die fünf besten Wochen. Keine Aktivierung. Die Rangliste ersetzt acht Kontrollen, ergänzt vier Strategien und übernimmt 33 frühere Einträge aus [RE130](../re121130/combined.csv). Der Sparplan zählt separat.

## RE131–135 · Getrennte Konten mit 1.000 USD

Basisfall jeweils erste Eröffnung. Rendite jährlich nach modellierten Kosten, vor Steuern. Rückgang vom bisherigen Höchststand einschließlich Startwert. Der letzte Wert gibt an, wie oft alle drei Ziele gemeinsam erreicht wurden.

| Modell | 2015–19 p. a. | Rückgang | 2020–Nov. 2026 p. a. | Rückgang | Ziel |
|---|---:|---:|---:|---:|---:|
| RE124 jährlich |13,71 %|13,78 %|16,86 %|24,05 %|4/8|
| RE131 jährlich mit Korrelation |13,89 %|12,74 %|14,62 %|22,78 %|4/8|
| RE133 dynamischer Übertrag |13,58 %|13,78 %|16,83 %|24,11 %|4/8|
| RE126 Korrelationsfilter |9,25 %|7,67 %|10,32 %|11,84 %|0/8|
| RE134 permanenter Abschlag |8,44 %|6,64 %|9,59 %|10,02 %|0/8|
| RE135 Marktbreite mit Korrelation |9,54 %|6,38 %|10,18 %|12,27 %|0/8|

Regeln und Daten folgen [RE121–130](../re121130/README.md). Der ETF-Anteil verteilt sich gleichmäßig auf SPY, QQQ und GLD. Das Korrelationssignal vergleicht den Mittelwert der drei paarweisen Korrelationen der letzten 63 und 252 Tagesrenditen vor Monatsbeginn. Nur ein strikt höherer kurzer Wert löst den Abschlag aus.

- RE131 reduziert RE124 bei Signal von 100 auf 75 % ETF-Quote. Der einmalige BTC-Startkauf erfolgt wie bei RE124 zum ersten BTC-Tageswert, auch bei verzögertem ETF-Start. Täglich werden Überschüsse über 50 USD oder 5 % des Kontos in der BTC-Reserve gesammelt. Verfügbares Cash einschließlich Zinsen geht bei der jährlichen Umschichtung an den ETF-Teil. Im jüngeren Basisfall kostet der Filter 367,40 USD Gewinn und senkt den Rückgang um 1,27 Prozentpunkte.
- RE133 überträgt die Reserve bei positivem BTC-Trend (Vortageswert über 200-Tage-Mittel) monatlich. Außerhalb des Jahresausgleichs werden nur neue Mittel investiert. Beträge bis zu drei Fixgebühren bleiben dann im ETF-Cash. Im jüngeren Basisfall stiegen die Kosten von 10,13 auf 28,01 USD und der Gewinn sank um 5,08 USD. In allen acht Fällen weniger Gewinn und höherer Rückgang als RE124.
- RE134 reduziert die gestufte ETF-Quote von RE103 stets um 25 Prozentpunkte, mindestens bleiben 25 %. Das BTC-Trendziel bleibt unverändert. RE135 wendet den gleichen Abschlag nur bei Korrelationssignal auf RE102 an. Das BTC-Ziel hängt weiter von der Marktbreitenregel vor Abschlag ab. In allen acht Fällen geringerer Rückgang und weniger Gewinn als RE102.

### RE132 · Monatlich sparen

1.000 USD Start, ab dem zweiten Monat 100 USD zu Monatsbeginn ins ETF-Konto, 9.200 USD insgesamt ab 2020. Gleiche Einzahlungstage unabhängig von der Ausführung. Rückgang des zeitgewichteten Index nach Bereinigung um externe Einzahlungen.

| 2020–November 2026 | Endwert USD | Gewinn USD | Rückgang |
|---|---:|---:|---:|
| RE126 |14.147,78|4.947,78|11,95 %|
| RE103 |14.388,25|5.188,25|13,38 %|
| RE81 jährlicher Ausgleich |16.919,78|7.719,78|23,24 %|
| Halten |16.415,79|7.215,79|24,68 %|

## RE136–140 · Belastung und Kontrolle

- [Krisen](crisis.csv) starten mit 1.000 USD im ersten Quartal 2020 und dem letzten Schlusswert 2021 für das Jahr 2022. RE134 verlor im ersten Quartal 3,59 % und 2022 insgesamt 6,51 %. Die maximalen Rückgänge innerhalb dieser Fenster waren 10,02 % und 7,17 %. Bei RE126 waren es 11,84 % und 10,57 %.
- Je Zeitraum erste oder zweite US-Eröffnung, jeweils reguläre und doppelte Kosten. Basis je ETF-Order 0,35 USD plus 0,03 %, BTC 0,10 % je Umsatz. Bruchstücke erlaubt. Zins auf liquide Mittel gemäß bisheriger Reihe abzüglich 0,5 Prozentpunkten, mindestens null. ETF-Eröffnung und BTC-Tagesbewertung sind zeitversetzt. Bei doppelten Kosten und zweitem Termin erreicht RE134 ab 2020 jährlich 9,20 % bei 8,98 % Rückgang.
- Nach Abzug der fünf höchsten positiven Wochenbeiträge in USD bleibt RE134 in allen Fällen positiv, mindestens 322,29 USD. Das ist eine Sensitivitätsrechnung ohne erneute Positionsberechnung.
- [Blocksimulation](bootstrap.csv) mit 10.000 simulierten Jahren je Modell und Zeitraum, zwölf Blöcke von jeweils 21 Handelstagen, gleiche Ziehungen wie RE119. In der jüngeren Stichprobe erreichten 1,05 % bei RE134, 3,30 % bei RE126 und 21,36 % bei RE131 mindestens 15 % Rückgang. Die wiederholt untersuchte Historie und neu kombinierten Renditen erlauben keine Prognose künftiger Wahrscheinlichkeiten.
- Aus dem Review von #2877 berücksichtigt die Gebührenrechnung die tatsächlich nach Kosten gehandelten Positionen. RE127 bewertet nach Vorliegen beider Tageswerte, vor der nächsten US-Eröffnung. Beim Wiedereinstieg gilt das neueste bekannte Monatsziel. [Abweichungen](changes.csv) über 0,00001 gegenüber den 64 Kontrollfällen gab es keine. Die Änderungen betreffen nur diesen Forschungsordner.
- Copilot #2889, #2890, #2891 und Claude #2885 prüfen Teilrechnungen unabhängig. 143 Monatsentscheidungen, je 564 Übertragsentscheidungen für RE131 und RE133 und 47.920 Tageswerte in 32 Sparplänen wurden einbezogen. Die Sparplanprüfung vergleicht Gewinn, Endindex und maximalen Rückgang. Keine unabhängige Prüfung der Marktdaten durch diese Agenten.

## Reproduktion

Python 3.11+, numpy, pandas, pyarrow. Im Ordner research/re131140 die zehn lokalen Datenquellen aus dem Cache von RE121–130 bereitstellen. Die Simulation bricht bei fehlenden Dateien ab. Ende 30. November 2026, 2027 bleibt gesperrt.

```sh
for f in ACWI.json DBC.json USMV.json QUAL.json btc.csv coinbase.csv fx.csv prices.parquet rates.csv yahoo.json
do
    ln -s "../re121130/$f" "$f"
done
python run.py
python -m unittest -q test_main
```

Für verify.py zusätzlich annual.py, targets.py, sweep.py und saver.py aus den genannten Referenzen auf PYTHONPATH legen. Der Vergleich schreibt acht CSV-Dateien in ein temporäres Verzeichnis und prüft sie byteweise gegen den unveränderten Stand. Acht eigene Tests und 18 Tests aus den vier Referenzen bestanden.
