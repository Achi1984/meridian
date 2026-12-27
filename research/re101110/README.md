# RE101–110 · BTC-Verlängerung und Umsetzung in Österreich

[Vorabplan #2849](https://github.com/Achi1984/meridian/issues/2849) · [Rang](rank.csv) · [Hauptfälle und zweite Quelle](main.csv) · [Kontrollen](control.csv) · [Risikovergleich](risk.csv) · [Jahresstarts](year.csv) · [Juni–November](new.csv) · [EUR](euro.csv) · [Meldungen](reports.csv) · [Steuerereignisse](events.csv)

**Kein Modell erfüllt das gemeinsame Ziel in allen acht Fällen.** Für weitere isolierte Beobachtung kommen RE103 und RE102 mit statischer BTC-Quote und verzinstem Cash als Kontrollen infrage. Keine Aktivierung. Die Kurse der bisherigen Testzeiträume wurden schon in anderen Experimenten verwendet. Keine Optimierung der Schwellen.

## RE101–105 und RE110

1.000 USD pro Start, Netto nach modellierten Gebühren vor Steuern. 950 USD im gestuften Dreierportfolio aus SPY, QQQ und GLD, 50 USD in einer separaten Reserve. Rechenregeln aus [RE95](../re91100/README.md). Die vier Fälle pro Zeitraum kombinieren Basiskosten und doppelte Kosten mit erster und zweiter Eröffnung. 0,03 % plus 0,35 USD pro ETF-Order, 0,10 % proportional bei BTC im Basisfall. Keine Mindestgröße bei BTC, Bruchteile, kein Hebel. Freie Mittel nach RE77 verzinst. Kein Geldtransfer zwischen den Teilen.

| Modell | 2020–Nov. 2026 Basisgewinn | Rendite p. a. | Rückgang | Schlechtester Calmar über beide Zeiträume | Ziel erreicht |
|---|---:|---:|---:|---:|---:|
| RE103 BTC-Trend |1114,91 USD|11,44 %|13,32 %|0,759|0/8|
| RE95 gestufte BTC-Quote |1132,39 USD|11,58 %|13,98 %|0,742|0/8|
| Statisches BTC-Ziel |1173,97 USD|11,89 %|14,87 %|0,717|1/8|
| RE102 Marktbreite |1033,82 USD|10,81 %|13,40 %|0,715|0/8|
| Cash |1003,39 USD|10,57 %|13,50 %|0,519|0/8|

Die erste Eröffnung ist der Basisfall. Rang nach dem niedrigsten Verhältnis von geometrischer Jahresrendite zu maximalem Rückgang über 2015–19 und 2020 bis November 2026. Mindestens 12 % annualisiert, unter 15 % Rückgang und positives Netto nach Abzug der fünf besten positiven Bewertungswochen als feste USD-Beiträge. Nur die statische Kontrolle mit verzögerter Ausführung und normalen Kosten erreicht das Ziel im jüngeren Zeitraum. Das ist keine Begründung für eine absichtliche Verzögerung.

- **RE101** übernimmt Coin Metrics bis 22.05.2026 und verkettet ab dann 192 tägliche Renditen von [Coinbase via FRED](https://fred.stlouisfed.org/series/CBBTCUSD). Beide Quellen enthalten den Anschlusswert. [Yahoo BTC-USD](https://finance.yahoo.com/quote/BTC-USD/history/) als zweite Fortsetzung verändert die Endgewinne um höchstens 0,20 USD. Zwölf Kontrollfälle bis zum bisherigen Stichtag reproduziert. RE95 fällt von 13,67 % auf 11,58 % p. a. Stichtage verschiedener Quellen sind zeitversetzt. ETF-Schluss und BTC-Bewertung sind keine synchron ausführbaren Kurse. Tagesendlimit 50 USD und 5 % nach Kosten, keine untertägige Garantie. dd enthält nur US-Handelstage, dd_calendar zusätzlich Wochenenden und Feiertage mit fortgeschriebenen ETF-Werten.
- **RE102** verwendet RE94 für das Dreierportfolio und dieselbe Marktbreitenquote für die BTC-Reserve. Unter 50 % Marktbreite eine weitere Stufe abwärts, Minimum 25 %, Erhöhung um höchstens eine Stufe je Monat. Historische Mitgliedschaft wie RE56, erster Signalabend 2015 ohne Zusatzfilter.
- **RE103** verwendet RE85 und investiert die verfügbare Reserve bis 50 USD nur, wenn der BTC-Schluss vor dem ersten US-Handelstag des Monats strikt über dem 200-Tage-Mittel einschließlich dieses Schlusses liegt. Entscheidung für beide Ausführungsvarianten gleich. Die erste Copilot-Referenz nutzte den aktuellen Schluss. Nach der Korrektur in #2856 stimmten beide Reihen vollständig überein. Die Hauptrechnung war bereits verzögert.
- **RE104** skaliert statisch und RE95 für jeden Jahresstart auf die kleinere prognostizierte Volatilität. Die Schätzung nutzt 252 vergangene gemeinsame Tagesrenditen mit den jeweiligen Anfangsgewichten, ohne Zins und Kosten. Der nicht eingesetzte Rest wird verzinst. Identisches Startbudget für Risiko, keine Garantie gleicher späterer Schwankungen. In 48 gepaarten Fällen gewinnt RE95 24-mal, verliert 20-mal, vier Gleichstände. Die vier Szenarien je Jahr sind abhängig.
- **RE105** startet unveränderte Regeln ohne Training in jedem Jahr von 2015 bis 2026, zuletzt nur elf Monate. Jede Variante gewinnt im Basisfall in acht von zwölf Abschnitten. Separater Start Juni bis November 2026 mit erstmals ergänzten BTC-Renditen. Alle fünf Basisfälle verlieren, von 70,32 USD (RE102) bis 88,77 USD (RE103). Teilperioden als Nettobetrag lesen. Kein unabhängiger Test der gesamten Strategie, da die ETF-Historie bekannt war. Der reservierte Zukunftszeitraum bleibt unberührt.

## RE106–109 · Österreich

Preisvergleich für einzelne Orders, Stand 27.12.2026. Keine Gewähr für die Aufnahme eines konkreten Instruments ins Brokerangebot. Börsenplatz, Spread, Fremdspesen, Sonderaktionen, Steuerservice und FX können die Reihenfolge ändern. EUR-Modell mit Xetra-Kursen und separatem Aufschlag von 0,05 % pro Transaktion. Keine Behauptung, dass alle Broker über Xetra zu diesen Preisen ausführen.

| Beispiel | Richtwert | Mindestbetrag für höchstens 0,5 % fixe Provision |
|---|---:|---:|
| [Trading 212 Invest](https://helpcentre.trading212.com/hc/de-de/articles/11471996799517) ohne Währungswechsel |0 EUR|0 EUR|
| [Scalable FREE](https://at.scalable.capital/trading) regulär |0,99 EUR|198 EUR|
| [Trade Republic](https://support.traderepublic.com/de-at/809-Was-ist-die-Ex_Post-Kosteninformation) |1 EUR|200 EUR|
| [flatex AT](https://www.flatex.at/preise/) weitere ETF-Einmalanlagen |ab 5,90 EUR|1180 EUR|

Scalable nennt für bestimmte PRIME-Käufe ab 250 EUR keine Provision. Die [österreichische Niederlassung](https://at.scalable.capital/steuereinfach) und das deutsche Depot unterscheiden sich bei der Steuerabfuhr. Die Simulation nutzt gleichbleibende Gebühren und keine Sonderaktionen.

**RE107** verwendet [SPYL](https://www.ssga.com/at/de/institutional/etfs/state-street-spdr-sp-500-ucits-etf-acc-spyl-gy), [XNAS](https://etf.dws.com/de-de/AssetDownload/Index/f9aaa547-b389-4116-9a1b-c48618a805ad/Factsheet.pdf) und [PPFB](https://www.ishares.com/de/privatanleger/de/produkte/258441/). PPFB ist ein Gold-ETC. Am 30.11.2026 lagen die Stückpreise bei 16,73, 57,67 und 64,75 EUR. Simuliert sind 2024 bis November 2026 mit 1.000 und 10.000 EUR. SXR8 als EUR-Signalgeber wie RE98 mit Vorlauf, Cash unverzinst. Gemeinsame verfügbare Xetra-Tage, Ausführung zur ersten Eröffnung, ganze Stücke abgerundet. Erst Verkäufe, dann größte Kaufdifferenzen zuerst. Kein Kredit.

**RE108** vergleicht jährliches Rebalancing, RE85 bei Zielwechsel und jährlich sowie Quartalsausführung mit und ohne Mindestbetrag. Im Quartalsfall wird die monatlich fortgeführte Quote zum Quartalsstart angewandt. Erste Investition und Endverkauf vom Mindestbetrag ausgenommen. Bei 1.000 EUR und 5,90 EUR Fixkosten blockiert die Schwelle 23 Aufträge. Nur sechs Orders bleiben, faktisch Kauf und Verkauf. Höhere Rendite ist dann kein Nachweis funktionierender Risikosteuerung.

| 1.000 EUR, 0,99 EUR Fixkosten | Orders | Gewinn vor Steuer | Rückgang | Nach Steuermodell |
|---|---:|---:|---:|---:|
| jährlich |10|650,15|16,05 %|469,90|
| RE85 |49|491,15|12,35 %|343,22|
| quartalsweise |27|493,55|16,34 %|350,78|
| Quartal mit Mindestbetrag |18|516,42|16,00 %|369,74|

**RE109** integriert die sechs Jahresmeldungen 2024–26 der [OeKB für SPYL](https://my.oekb.at/kapitalmarkt-services/kms-output/fonds-info/sd/af/f?isin=IE000XZSV718) und [XNAS](https://my.oekb.at/kapitalmarkt-services/kms-output/fonds-info/sd/af/f?isin=IE00BMFKG444). ISIN, Melde-ID, Meldedatum, ausschüttungsgleiche Erträge, anrechenbare ausländische Quellensteuer und Korrektur der Anschaffungskosten je Anteil in USD stehen in reports.csv. Umrechnung mit [DEXUSEU](https://fred.stlouisfed.org/series/DEXUSEU) am Meldetag. events.csv verknüpft die gemeldeten Werte mit Stückzahlen. Modell für Privatanleger ohne Option mit [27,5 %](https://www.bmf.gv.at/themen/steuern/sparen-veranlagen/besteuerung-kapitalertraege-inland.html) auf gemeldete Erträge abzüglich Quellensteuer sowie auf positive jährliche realisierte Nettokursgewinne aus fortgeschriebenen Durchschnittskosten ohne Gebühren. Steuer extern gezahlt, kein Verlustvortrag, vereinfachte Behandlung des ETC, keine persönliche Steuerabrechnung. Steuerereignisse nur für die EUR-Rechnung. Keine nachträgliche Übertragung auf US- oder BTC-Ergebnisse.

## Reproduktion

Python 3.11+, pandas, numpy, pyarrow in research/re101110. Keine Rohkursveröffentlichung. Ein geänderter Datenbestand stoppt die Reproduktion bei abweichenden Prüfsummen.

```sh
cp ../re7680/rates.csv .
curl -fsSL https://github.com/Johnbrick123/sp500-data/releases/download/snapshot-2026-12/prices.parquet -o prices.parquet
curl -fsSL https://raw.githubusercontent.com/coinmetrics/data/f1a36afb962731c387bb03982758ab0103063da5/csv/btc.csv -o btc.csv
python run101.py
python austria.py
python -m unittest -q test_main
```

Optional für verify.py die Referenzmodule chain (#2854), bread (#2855), trend (#2856, 9f50b26) und budget (Claude #2851) in den Suchpfad legen. Die unabhängigen Gegenrechnungen prüfen beide Kursreihen und 10.164 Trendwerte inklusive Vorlauf, 143 Marktbreitenquoten und zwölf Risikobudgets. Acht Ausgabedateien bei Wiederholung bytegleich.
