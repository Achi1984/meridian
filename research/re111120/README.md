# RE111–120 · Weltaktien, Rotation und Verlustschutz

[Vorabplan #2858](https://github.com/Achi1984/meridian/issues/2858) · [34 Strategien und Kontrollen](rank.csv) · [272 Simulationen](scores.csv) · [Stresstest](bootstrap.csv) · [Rotation](rotation.csv)

**Kein Ansatz erfüllt das Ziel in allen acht Fällen.** RE103 bleibt nach dem niedrigsten Calmar vorn. RE102 hatte im schlechtesten Fall mit 14,16 % einen ähnlich hohen Rückgang wie RE103 mit 14,18 %. RE118 verbessert den monatlichen Ausgleich nach Kosten in allen Fällen, hält Verluste aber nicht unter 15 %. Die Rangfolge beschreibt historische Simulationen. Sie dient keiner automatischen Handelsfreigabe.

## RE111 · Zwei getrennte Paperkandidaten

[Konfiguration](candidates.json) · [RE102 Monatsstände](re111_breadth.csv) · [RE103 Monatsstände](re111_trend.csv)

Beide Konten sind deaktiviert. Der Code akzeptiert nur den lokalen historischen Modus. Er enthält weder Orderverbindung noch Zeitplan. Pro Start 950 USD ETF-Teil und 50 USD in einer separaten BTC-Reserve. RE102 verwendet die Marktbreitenquote für beide Teile, RE103 die gestufte RE85-Quote und den BTC-Trend vom Vortag. Der BTC-Anteil ist bei der täglichen Bewertung auf 50 USD und 5 % begrenzt. Kurse zwischen den Bewertungszeitpunkten können davon abweichen. Je Konto 143 Monatsstände aus den zwei getrennten Basisläufen. Der Januar 2020 startet wieder mit 1.000 USD. Keine Live- oder Paper-Fills. Definitionen und Datenverknüpfung wie [RE101–110](../re101110/README.md).

## RE112–118 · Was ändert sich durch die neuen Regeln?

Jahresrendite nach modellierten Kosten und größter Rückgang aus Schlusswerten. Basisfall mit erster Eröffnung und jeweils 1.000 USD Startkapital. Alle Angaben in Prozent.

| Modell | 2015–19 p. a. | Rückgang | 2020–Nov. 2026 p. a. | Rückgang |
|---|---:|---:|---:|---:|
| RE81 jährlich je ein Drittel |10,90|13,46|15,91|23,08|
| RE85 gestufte Quote |6,60|10,16|10,94|14,04|
| RE102 Marktbreite + BTC |9,57|8,43|10,81|13,40|
| RE103 BTC-Trend |9,18|9,96|11,44|13,32|
| RE112 Weltaktien |7,34|15,55|12,36|23,79|
| RE113 geringe Volatilität |9,78|8,74|10,41|23,46|
| RE113 Qualität |9,55|13,75|13,67|23,77|
| RE114 Anleihenreserve |6,49|10,47|10,33|17,27|
| RE115 Rotation |0,19|16,78|14,39|19,81|
| RE116 Rohstoffkorb |8,71|21,10|15,72|29,21|
| Monatlich gleiche Drittel |10,30|12,88|14,81|23,92|
| RE118 Toleranzband |11,39|12,01|16,13|23,11|

- RE112 bündelt die zwei Aktienanteile in ACWI, RE113 jeweils in USMV oder QUAL. Gewicht zwei Drittel Aktien, ein Drittel GLD, jährlich zum Januar zurückgesetzt. USMV und QUAL sind US-Aktienfaktoren. ACWI enthält auch US-Aktien. Keine der drei Regeln schlägt RE81 bei der Jahresrendite in beiden Basiszeiträumen.
- RE114 ersetzt den verzinsten Rest von RE85 durch SHY (US-Staatsanleihen mit ein bis drei Jahren Laufzeit). Gleiche Zieltermine. In allen acht Fällen weniger Gewinn, höhere Kosten und höherer Rückgang als bei RE85.
- RE115 wählt am Monatsende die zwei stärksten aus ACWI, GLD, DBC und SHY nach 252 Handelstagen Gesamtrendite. Alphabetische Entscheidung bei Gleichstand. Je 50 % bei Wechsel der Zusammensetzung und im Januar. Ein Tausch der Rangplätze allein löst keine Order aus. Trotz des starken jüngeren Ergebnisses letzter Rang. Die schlechteste Jahresrendite über einen gesamten Testabschnitt beträgt −0,44 % p. a.
- RE116 ersetzt Gold durch den Rohstofffonds DBC im jährlichen Dreierportfolio. 2020 bis November 2026 steigt der Rückgang auf 29,21 %. Die Rohstoffentwicklung ist im Produktkurs enthalten.
- RE117 berechnet den ungesicherten EUR-Wert aus USD-Kontostand mal DEXUSEU vom vorigen US-Handelstag vor dem Start geteilt durch DEXUSEU am Bewertungstag. Fehlende Wechselkurse maximal sieben Kalendertage fortgeschrieben. RE103 spät erreicht damit 11,97 % p. a. und 14,32 % Rückgang in EUR gegenüber 11,44 % und 13,32 % in USD. Keine Absicherungskosten, Wechselgebühren oder österreichischen Steuern enthalten. fx_effect bezeichnet den Unterschied der Gewinne bei je 1.000 Einheiten Startkapital.
- RE118 prüft am Monatsende, ob ein Gewicht mindestens fünf Prozentpunkte vom Drittel abweicht. Dann werden alle drei Anteile zur nächsten bzw. übernächsten Eröffnung auf Drittel zurückgesetzt. Im jüngeren Basisfall 11,14 statt 90,35 USD Kosten gegenüber monthly. Mehr Gewinn in acht von acht Fällen, geringerer Rückgang in sieben. Gegenüber dem jährlichen RE81 sechs von acht Gewinnvergleichen gewonnen, vier von acht mit geringerem Rückgang. Keine Suche nach einer besten Bandbreite.

## RE119 · Zusammenhängende Verlustphasen

Pro Zeitraum und Modell 10.000 künstliche Jahre aus zwölf mit Zurücklegen gezogenen Blöcken zu je 21 aufeinanderfolgenden US-Handelstagen. Derselbe Startindex je Block für alle Modelle. Zufallsstartwert 111120. Bereits abgerechnete tägliche Basisrenditen inklusive Anfangs- und Endkosten. Keine Signalerzeugung an künstlichen Blockgrenzen. Abhängigkeiten über längere Phasen können verloren gehen. Die Häufigkeiten sind keine Zukunftswahrscheinlichkeiten.

| Daten ab 2020 | Rendite 5. Perzentil | Rückgang 95. Perzentil | Anteil Rückgang ≥15 % |
|---|---:|---:|---:|
| RE103 |−5,61 %|15,58 %|6,13 %|
| RE102 |−5,94 %|15,59 %|6,19 %|
| RE115 |−7,70 %|19,99 %|17,72 %|
| RE118 |−10,35 %|24,86 %|29,31 %|
| RE81 |−10,40 %|24,78 %|29,08 %|

## RE120 · Vergleichsgrundlage

Zwei Perioden × normale und doppelte Kosten × erste und zweite Ausführung. Sortierung nach dem niedrigsten Verhältnis aus geometrischer Jahresrendite und maximalem Rückgang (Calmar). Ziel je Fall mindestens 12 % annualisiert, unter 15 % Rückgang und positives Netto nach Abzug der fünf besten positiven Bewertungswochen als feste USD-Beiträge. RE88 erreicht vier von acht, verfehlt das Verlustziel in der jüngeren Periode. static erreicht einen von acht, alle übrigen null. RE88 wurde mit derselben eingefrorenen Regel bis November verlängert. Keine nachträgliche Auswahl aus den Stressfällen.

Enthalten sind die aktiven RE76–79-Regeln, Dreierportfolio halten, RE81–88, RE91–96, RE102–103, statische BTC- und Cash-Kontrolle zu RE85 und die neuen Varianten. RE76–79 übernehmen die historische Signalverzögerung einschließlich ihrer ursprünglichen Behandlung des Haltekerns. RE88 hat eine separate BTC-Reserve ohne Nachkauf. Die Modellgruppen sind keine identischen Risikobudgets. ETF-Kosten 0,03 % plus 0,35 USD je Order und BTC 0,10 % proportional, jeweils auch doppelt. Bruchteile, sofort verfügbarer Verkaufserlös, kein Hebel, Schlussliquidation. Keine Brokerprüfung. Gemeinsame Bewertung an US-Handelstagen kann BTC-Wochenendverluste ausblenden. Alle historischen Vergleiche verwenden bereits bekannte Zeiträume. Die unabhängige Zukunftsperiode bleibt gesperrt.

## Quellen und Reproduktion

Python 3.11+, pandas, numpy und pyarrow, aus research/re111120. RE56-Kurssnapshot für SPY, QQQ, GLD, TLT und SHY. Für ACWI, USMV, QUAL und DBC Yahoo Finance Tagesdaten mit bereinigtem Schluss und entsprechend skalierter Eröffnung. [USD je EUR](https://fred.stlouisfed.org/series/DEXUSEU) von FRED. Preis- und FX-Prüfsummen stoppen den Lauf bei Abweichung. Marktdaten liegen außerhalb dieses PRs.

```sh
cp ../re7680/rates.csv .
curl -fsSL https://github.com/Johnbrick123/sp500-data/releases/download/snapshot-2026-12/prices.parquet -o prices.parquet
curl -fsSL https://raw.githubusercontent.com/coinmetrics/data/f1a36afb962731c387bb03982758ab0103063da5/csv/btc.csv -o btc.csv
python run111.py
python -m unittest -q test_run111
python -c 'from validate import continuity; continuity()'
```

Der Abgleich erfasst sechs Kennzahlen je historischem Konto für 200 Fälle. Für python validate.py zusätzlich paper.py aus Claude #2862 und die unabhängigen Copilot-Module weights.py (#2864), reserve.py (#2865) und momentum.py (#2863) auf PYTHONPATH legen. Gegenprüfung an 143 Monatsentscheidungen, darunter 286 Gruppen von Zielbeträgen für RE102 und RE103. Sämtliche sechs Ergebnistabellen wurden bei erneuter Ausführung bytegleich erzeugt.
