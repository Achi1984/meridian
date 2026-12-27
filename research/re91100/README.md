# RE91–100 · Was kostet der Verlustschutz?

[Vorabplan #2840](https://github.com/Achi1984/meridian/issues/2840) · [Rangliste](ranking_91.csv) · [US-Simulationen](results_91.csv) · [Zielgewichte](signals_91.csv) · [BTC](btc_91.csv) · [Krisen](crises_91.csv) · [Euro](euro.csv)

**Keine Freigabe.** RE81 führt beim niedrigsten Calmar der acht Hauptfälle. RE94 hatte in der Hauptgruppe den kleinsten maximalen Rückgang. RE95 erreicht im kürzeren jüngeren BTC-Test viermal das Doppelziel, im älteren keinmal. Eine zusätzliche Beobachtung im Paperbetrieb wäre für RE94 und RE95 jeweils mit Kontrolle interessant. Es wurde kein Konto angelegt.

## RE91–96 und RE100

1.000 USD pro unabhängigem Start. Nettogewinn nach modellierten Handelskosten vor Steuern. Basiskosten und erste Eröffnung. Die letzten beiden Spalten beziehen sich auf alle acht Kombinationen aus Zeitraum, Kosten und Ausführung. Sortierung nach niedrigstem Calmar (annualisierte geometrische Rendite geteilt durch maximalen Rückgang), bei Gleichstand nach niedrigster Jahresrendite.

| Regel | Gewinn 2015–19 USD | Gewinn 2020–Nov. 2026 USD | Jahresrendite spät | Max. Rückgang spät | Größter Rückgang aller Fälle | Min. Calmar |
|---|---:|---:|---:|---:|---:|---:|
| RE81 jährlich gleiche Drittel |677,26|1774,42|15,91 %|23,08 %|23,14 %|0,683|
| RE91 zwei halbe Konten |500,40|1366,17|13,27 %|18,83 %|19,53 %|0,640|
| RE94 Marktbreite |409,43|951,49|10,15 %|13,26 %|13,87 %|0,632|
| RE85 gestuft |376,49|1049,86|10,94 %|14,04 %|14,70 %|0,526|
| RE92 Goldquote konstant |391,21|1086,27|11,22 %|16,82 %|18,12 %|0,457|
| RE93 sofortiger Wiedereinstieg |366,94|1020,42|10,71 %|19,86 %|20,59 %|0,416|
| RE96 wöchentlich |261,62|1064,01|11,05 %|15,02 %|18,75 %|0,147|

Kein Hauptfall erfüllt zugleich mindestens 12 % annualisierte Rendite, unter 15 % Rückgang und positives Netto ohne die fünf besten positiven Bewertungswochen. Letztere werden als feste USD-Beiträge vom Endergebnis abgezogen. Die Auswertung nutzt Schlusswerte inklusive Startkapital. Die historischen Zeiträume wurden wiederholt verwendet und sind keine unabhängigen Vorwärtstests.

- [Grundregeln wie RE81–90](../re8190/README.md). Je ETF 0,03 % plus 0,35 USD oder doppelt. Kauf zur ersten oder zweiten Eröffnung, Liquidation am letzten Schluss. Freie USD wie RE77 verzinst. Bruchteile und sofort verfügbare Verkaufserlöse. Kein Hebel.
- RE91 startet RE81 und RE85 mit jeweils 500 USD, getrennten Orderkosten und ohne Transfers. RE92 hält bei Zielorders ein Drittel GLD und wendet die RE85-Stufe auf SPY und QQQ an.
- RE93 investiert zum Monatswechsel sofort wieder bis zur erlaubten Quote. RE94 reduziert die Zielquote um weitere 25 Prozentpunkte, wenn unter der Hälfte der auswertbaren historischen Indexmitglieder über ihrem 200-Tage-Mittel schließen. Minimum 25 %. Erhöhung höchstens eine Stufe pro Monat. Marktbreite aus RE56. Am ersten Signalabend für Januar 2015 fehlt sie, daher dort keine zusätzliche Reduktion. RE96 prüft die ursprüngliche RE85-Regel am ersten Handelstag der Woche anhand des vorherigen Schlusses. Keine nachträgliche Auswahl von Schwellenwerten.
- Alle 16 Kontrollläufe für RE81 und RE85 reproduzieren die sechs Vergleichskennzahlen aus RE90.

### RE95 separat

950 USD RE85 plus 50 USD Reserve. Am Monatswechsel setzt die BTC-Variante als Ziel 50 USD mal RE85-Quote, die statische Kontrolle 50 USD und die Cash-Kontrolle null. Keine Transfers, daher kann der BTC-Teil nur aus verfügbarem Cash aufgestockt werden. Täglicher Verkauf über 50 USD oder 5 % des Gesamtwerts nach Kosten. Keine untertägige Garantie. Gebühren 0,10 % bzw. 0,20 %. Ausführung zum Tageswert, US-Marktwerte am Wochenende fortgeschrieben. Die BTC-Kurszeit liegt nicht exakt auf dem ETF-Schluss. Rückgänge aus gemeinsamen US-Handelstagen können Wochenendverluste unterschätzen.

| 2020–22.05.2026 Basis | Nettogewinn USD | Jahresrendite | Rückgang |
|---|---:|---:|---:|
| Verzinstes Cash |1139,60|12,65 %|13,50 %|
| Statisches BTC-Ziel |1315,79|14,05 %|14,87 %|
| RE95 |1266,60|13,67 %|13,98 %|

Die statische Kontrolle verdient in allen acht Fällen mehr als RE95. Im späten Kostenstress bei erster Eröffnung fällt sie um 15,67 %, RE95 um 14,70 %. Die Cash-Kontrolle erreicht im jüngeren Basisfall bereits beide Zielwerte. RE95 erzielt 2015–19 nur 8,40 bis 9,28 % pro Jahr. Abweichender Endtermin wegen des eingefrorenen Coin-Metrics-Datensatzes, daher kein gemeinsamer Rang.

### RE97 · Frühere Krisen

Eigene Starts, gleicher Kosten- und Verzögerungstest, 36 Fälle. 2000–02 ersetzt verzinstes Cash das damals fehlende GLD. Im Basisfall verliert RE81 über die Periode 41,06 %, RE85 verliert 20,94 %. Größte Rückgänge 50,42 % und 24,32 %. 2008–09 mit GLD liegen die Rückgänge bei 37,09 % und 14,49 %. Die Krisen ergänzen die Hauptauswertung für die dort verfügbaren Reihen. Keine Rückrechnung von RE94 mit heutigen Indexmitgliedern.

## RE98–99 · Umsetzbarkeit in Österreich

Gemeinsame EUR-Kurse auf Xetra vom 03.01.2022 bis 30.11.2026. Zwei Tage mit fehlenden Kursen (24.10.2025, 06.03.2026) entfallen. Eigenständiges Signal aus SXR8 mit Vorlauf. Cash unverzinst. Ausführung zur ersten Eröffnung. Bruchteile sind ein rechnerischer Vergleich. Bei ganzen Stücken wird nach unten gerundet. Ein fehlender Zielwert erhält den Status incomplete. Verfügbarkeit im individuellen Depot und Orderannahme bleiben ungeprüft.

| Produkt | ISIN | Eröffnung 03.01.2022 |
|---|---|---:|
| [iShares Core S&P 500 UCITS ETF](https://www.ishares.com/de/privatanleger/de/produkte/253743/) SXR8 | IE00B5BMR087 |430,79 EUR|
| [iShares NASDAQ 100 UCITS ETF](https://www.ishares.com/de/privatanleger/de/produkte/253741/) SXRV | IE00B53SZB19 |817,10 EUR|
| [iShares Physical Gold ETC](https://www.ishares.com/de/privatanleger/de/produkte/258441/) PPFB | IE00B4ND3602 |31,39 EUR|

PPFB ist ein ETC, kein UCITS-Fonds. Bei 1.000 EUR verfehlen sämtliche Ganzstückvarianten mindestens eine Zielposition. Schon ein Stück beider Aktien-ETFs kostet zusammen 1.247,89 EUR. 10.000 EUR dienen nur als Stückelungstest.

Modellkosten 0,05 % plus 1 oder 5,90 EUR je Order. Letzteres orientiert sich am [Einstiegspreis für weitere ETF-Einmalanlagen](https://www.flatex.at/preise/). Fremdspesen, Sonderkonditionen, Mindestbeträge und Verfügbarkeit von Bruchteilen sind nicht verifiziert. Bei 1.000 EUR und Bruchteilen erzielt RE81 vor Steuer mit 1 bzw. 5,90 EUR Fixkosten 877,90 bzw. 744,48 EUR Gewinn. RE85 fällt von +442,77 auf −266,92 EUR. RE91 kann bei 5,90 EUR die Umschichtung eines Teilkontos am 01.07.2026 nicht finanzieren. Fehlende Ergebnisse sind kein Nullgewinn.

Steuer-Sensitivität für das EUR-Beispiel, keine individuelle KESt-Berechnung. 27,5 % auf positive jährliche Summen realisierter Kursgewinne aus gleitenden Durchschnittskosten ohne Gebühren, vereinfacht für alle drei Instrumente. Steuer aus externen Mitteln, rechnerischer Abzug am Ende. Kein jahresübergreifender Verlustvortrag. Keine konkreten Fondsmeldungen, ausschüttungsgleichen Erträge, steuerlichen Einstandskorrekturen, produktspezifische ETC-Einstufung oder persönliche Verlustverrechnung. Die Spalte after_proxy ist kein verifizierter Nachsteuergewinn. Quellen [BMF](https://www.bmf.gv.at/themen/steuern/sparen-veranlagen/besteuerung-kapitalertraege-inland.html) und [OeKB](https://www.oekb.at/kapitalmarkt-services/unser-datenangebot/fonds/steuerdaten).

## Reproduktion

Python 3.11+, numpy, pandas, pyarrow. Im Ordner research/re91100. Die US-Quellen sind wie bei RE81 fixiert. history_rates.csv enthält [DGS3MO](https://fred.stlouisfed.org/series/DGS3MO) für 1999–2002 und 2007–09. europe.py lädt Xetra-Tageswerte aus Yahoo Finance und stoppt bei geänderter Prüfsumme. Externe Kursdienste können Rückfragen drosseln oder Daten revidieren.

```sh
cp ../re7680/rates.csv .
curl -fsSL https://github.com/Johnbrick123/sp500-data/releases/download/snapshot-2026-12/prices.parquet -o prices.parquet
curl -fsSL https://raw.githubusercontent.com/coinmetrics/data/f1a36afb962731c387bb03982758ab0103063da5/csv/btc.csv -o btc.csv
python study91.py
python europe.py
python -m unittest -q test_study91
```

Optional für check91.py die Referenzmodule gold.py (#2845), btc.py (#2846), mix.py (#2847) und levels.py (#2842) auf PYTHONPATH legen. Gegenprüfung inklusive Vorlauf und Nebenrechnungen mit 17.008 Kontoständen, 203 Goldquoten, 2.178 Stufenwerten und 50.992 BTC-Berechnungen inklusive Nullorders. Alle sechs Ergebnistabellen bei Wiederholung bytegleich.
