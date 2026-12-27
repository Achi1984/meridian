# RE81–90 · Wie viel bringt der gestufte Wiedereinstieg?

[Vorabplan #2830](https://github.com/Achi1984/meridian/issues/2830) · [Rangliste](ranking.csv) · [Konten](results.csv) · [Zielgewichte](targets.csv) · [Krisen](events.csv) · [BTC](btc_results.csv) · [Zusatzvergleich](common.csv)

**RE81 führt ohne zusätzliche Volatilitätssteuerung. RE84 begrenzt Verluste am stärksten.** RE85 nimmt mehr von der Erholung mit. Keine Variante erreicht in allen acht Grundszenarien zugleich 12 % annualisierte Rendite und weniger als 15 % maximalen Rückgang. Keine Aktivierung.

## Je 1.000 USD nach modellierten Basiskosten

Ausführung zur ersten Eröffnung nach Signal. Netto in USD über die jeweilige Periode, maximaler Rückgang aus Schlusswerten in Prozent. Zwei getrennte Starts. Die letzte Spalte zeigt den niedrigsten Calmar über beide Zeiträume, beide Kostensätze und beide Ausführungstermine ohne zusätzliche Volatilitätssteuerung.

| Regel | 2015–19 Netto | Rückgang | 2020–Nov. 2026 Netto | Rückgang | Min. Calmar |
|---|---:|---:|---:|---:|---:|
| Halten |709,33|14,95|1658,98|24,97|0,606|
| RE81 jährlich je ein Drittel |677,26|13,46|1774,42|23,08|0,683|
| RE82 inverse Volatilität |624,39|14,09|1557,77|22,26|0,647|
| RE83 Kern und Satellit |334,10|10,76|1164,78|17,58|0,412|
| RE84 jährlich zurück |358,25|7,67|671,92|12,10|0,610|
| RE85 monatlich zurück |376,49|10,16|1049,86|14,04|0,526|
| RE86 Goldreserve |409,65|16,85|1135,90|25,06|0,355|
| RE87 mit TLT |548,10|10,00|1038,54|25,52|0,418|

RE85 gewinnt spät gegenüber RE84 rund 378 USD, gibt dafür 1,94 Prozentpunkte beim Rückgang auf. Im frühen Zeitraum beträgt der Mehrgewinn nur 18,25 USD. Über alle acht Fälle von RE85 bleibt der maximale Rückgang unter 14,70 %. Das ist eine historische Beobachtung ohne Verlustgarantie. Selbst nach Abzug der fünf besten positiven Bewertungswochen verbleiben mindestens 168,56 USD. Jeweils feste USD-Beiträge, keine neue Handelsfolge.

### RE81–87

SPY, QQQ und GLD sind die Basiswerte. Halten startet zu gleichen Teilen. RE81 stellt die Drittel im Januar wieder her. RE82 gewichtet dann proportional zum Kehrwert der Stichprobenvolatilität der letzten 252 Tagesrenditen. RE83 investiert pro Drittel 60 % dauerhaft und 40 % bei aktivem RE78-Signal (20/10-Ausbruch und Schluss über SMA200). Bei RE84 und RE85 verringert jeder unterschrittene SPY-Durchschnitt über 50, 100 und 200 Tage die gemeinsame Zielquote um 25 Prozentpunkte. Sofortige Reduktion bei monatlicher Prüfung. RE84 erhöht nur im Januar direkt auf das Ziel. RE85 erhöht monatlich um höchstens 25 Punkte. RE86 investiert die RE85-Reserve zusätzlich in GLD. RE87 nimmt TLT als vierten gleichgewichteten ETF auf.

Schlussdaten inklusive des letzten Börsentags des Vormonats. Umschichtung bei Zielwechsel und jährlich, außer beim reinen Halten. Verkauf und Kauf zum selben bereinigten Eröffnungskurs je ETF, gemeinsame Kostenrechnung ohne Kredit. Kosten 0,03 % plus 0,35 USD je gehandeltem ETF und doppelt. Vergleich erste und zweite Eröffnung inklusive Erstkauf. Liquidation am letzten Schluss. Freie USD wie RE77 verzinst. Bruchteile, keine Steuern oder Währungsumrechnung. Das Modell unterstellt sofort verfügbare Verkaufserlöse.

### RE88 · Separates Zeitfenster

950 USD RE81 plus 50 USD in BTC gegen 50 USD verzinste Reserve. BTC-Kauf am ersten Tageswert, keine Nachkäufe, täglicher Verkauf des Betrags über 50 USD, verzinste Erlöse. BTC je Transaktion 0,10 % bzw. 0,20 %. Der ETF-Verzug betrifft nur ETFs. Tageswerte von Coin Metrics und ETF-Schluss sind zeitlich versetzt. Der Nettovergleich benutzt US-Handelstage und erfasst keine zwischenzeitlichen Wochenendverluste. Das Modell setzt Ausführung zum Tageswert auch für kleine Beträge voraus.

Die feste USD-Grenze ergibt einmal 5,0013 % nach Kosten. Die zusätzlich geprüfte Variante capped schneidet zum Tageswert auch auf 5 % des aktuellen Gesamtwerts nach Kosten zurück. ETF-Werte am Wochenende fortgeschrieben. Keine Intraday-Garantie. Die Ergebnisse ändern sich um weniger als einen Cent. Mit dieser Grenze verbessert sich der Nettogewinn bei Basiskosten früh um 187,20 USD und spät bis 22.05.2026 um 141,40 USD. Im späten Fenster steigt der Rückgang von 22,29 % auf 22,75 %. Wegen der abweichenden Historie kein Rang.

### RE89–90 · Belastungsproben

Renditen der fortgeführten Konten in Prozent, Basisfall. Rückgang separat in events.csv.

| Zeitraum | RE81 | RE84 | RE85 |
|---|---:|---:|---:|
| Q4 2018 |−8,76|−3,11|−6,57|
| Q1 2020 |−9,43|−4,17|−4,17|
| 2022 |−17,07|−7,40|−12,14|

Rang nach niedrigstem Quotienten aus geometrischer Jahresrendite und maximalem Rückgang, dann niedrigster Jahresrendite. raw bezeichnet die Grundregel, cap10 begrenzt die geschätzte Volatilität bei jeder geplanten Zielorder auf 10 % (252 vorherige gemeinsame Tagesrenditen, Jahresfaktor √252, ohne Hebel). Im cap10-Rang liegt Halten vorn, prüft aber nur zum Start und realisiert bis 17,47 % Volatilität. Identisches realisiertes Risiko ist nicht gegeben.

Als nachträgliche Sensitivitätsprüfung berechnet common.py dieselbe Grenze für alle monatlich, auf Basis der inzwischen verschobenen Gewichte eines virtuellen unskalierten Kontos. Es handelt bei normalem Termin, greifender Begrenzung oder deren Aufhebung. Dabei führt RE84 vor RE85 nach minimalem Calmar (0,568 und 0,461). Die monatliche Ausführung kostet bei RE81 spät im Basisfall 87,85 USD. Kein Austausch der ursprünglichen Rangliste. Wiederverwendete historische Daten, kein unabhängiger Zukunftstest.

## Reproduktion

Python 3.11+, pandas, numpy und pyarrow. Im Ordner research/re8190 ausführen. Die Quelldateien werden mit den Prüfsummen von RE56 und RE63 kontrolliert. Kein Abruf aus einem Handelskonto.

```sh
cp ../re7680/rates.csv .
curl -fsSL https://github.com/Johnbrick123/sp500-data/releases/download/snapshot-2026-12/prices.parquet -o prices.parquet
curl -fsSL https://raw.githubusercontent.com/coinmetrics/data/f1a36afb962731c387bb03982758ab0103063da5/csv/btc.csv -o btc.csv
python portfolio.py
python common.py
python -m unittest -q test_portfolio
```

Optional für validate.py die Referenzmodule orders.py aus #2837 (e98b751), inverse.py aus #2835 (a8cd8f9) und core.py aus #2836 (f23edb2) in den Python-Suchpfad legen. 2.720 Kostenberechnungen, zwölf inverse Gewichtungen und 143 Kernentscheidungen stimmten überein. Alle Ergebnistabellen wurden bei Wiederholung bytegleich erzeugt.
