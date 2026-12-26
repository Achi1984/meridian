# MQ09 · ALGO in getrennten Zeitfenstern

**Keine Freigabe.** Die 240-Minuten-Regel übersteht in beiden kurzen OKX-Fenstern die Kombination aus doppelten Kosten und Entfernung der drei besten Gewinne. Der längere Binance-Vergleich dieser Regel verliert über 365 Tage vor dem zusätzlichen Stress 310,31 USDT. Die Märkte, Enddaten und Kostenverfahren unterscheiden sich. Keines der Archive ist ein neuer Blindtest.

## OKX aus Rohdaten

Start je Zelle mit 1.000 USDT, keine Übernahme offener Positionen über die Grenze. A umfasst den 23.10.2026 ab 01:00 UTC bis 02.12., B den 03.12. bis 20.12. UTC. Die vier Haltedauern verwenden dieselbe Eintrittsregel aus V12.67. Die Spalten unter Stress verdoppeln die Kosten und entfernen anschließend bis zu drei größte positive Abschlüsse ohne Neubelegung oder nachträgliche Größenänderung.

| Minuten | A Trades | A netto | A unter Stress | B Trades | B netto | B unter Stress |
|---:|---:|---:|---:|---:|---:|---:|
|60|17|70,03|−23,20|41|288,30|−40,38|
|120|14|116,23|−0,26|31|297,72|29,76|
|240|14|169,61|36,06|23|467,98|74,88|
|480|13|71,64|−72,21|16|329,35|−130,11|

Die 23 Trades der 240-Minuten-Regel in B verteilen sich auf nur fünf Gruppen. Alle Rohsignale mit weniger als 24 Stunden Abstand zum vorigen Rohsignal bilden jeweils eine zusammenhängende Gruppe, unabhängig von der Kontobelegung. Ohne die beste Gruppe und mit doppelten Kosten verbleiben bei 240 Minuten +93,57 und +108,54 USDT. Diese Gruppierung garantiert keine statistische Unabhängigkeit. Bei 480 Minuten bleibt in B ein offener Trade unbewertet.

Viertelstunden, 100 Kerzen Vorlauf aus #2195. Signal am letzten Schluss, Hoch mindestens 2 % über dem Eröffnungskurs vier Kerzen zuvor, rote Kerze, Schluss mindestens 0,5 % unter dem Hoch, Volumen mindestens 1,5-mal Median der 96 vorherigen Kerzen. Modellierter nächster Eröffnungskurs, keine bestätigten Ausführungen. Haltefrist fix. Nominal höchstens 1.000 USDT und höchstens Kontostand. Sieben Basispunkte je Seite inklusive Slippage. Historisches Funding zum Eröffnungskurs angenähert, Eintritt ausgenommen, Austritt einbezogen. Doppelte Kosten mit neuer Positionsgrößenrechnung. Zusätzliche Kontrollläufe mit konstantem Nominal für 120 und 240 Minuten stimmen auf vier Dezimalstellen mit den vier Archivwerten von scripts/reversal240/variants.csv überein. #2199 untersucht Mehrcoin-Portfolios und liefert daher keine ALGO-Einzelkonten.

## Binance USD-M aus publizierten Ergebnissen

V12.155, feste Schwelle 2 %, 240 Minuten, Ende 30.11.2026 UTC. Nur die Kostenrechnung und Entfernung der drei besten Trades wurden aus den archivierten Ergebnissen geprüft. Kein erneuter Rohdatenlauf. Die Fenster überlappen und dürfen nicht addiert werden. Doppelte Kosten bei unveränderten Mengen.

| Tage | Abschlüsse | Netto | 2× | 2× ohne drei | Max. DD |
|---:|---:|---:|---:|---:|---:|
|90|41|244,63|187,82|−27,16|10,88 %|
|180|71|44,89|−44,62|−227,44|24,65 %|
|365|155|−310,31|−455,09|−576,05|49,81 %|

## Reproduktion

- OKX aus GitHub-Actions-Artefakt 17409008188 im selben Repository. SHA-256 und 5.760 Kerzen sowie 180 Funding-Zeitpunkte werden geprüft. Die Datei enthält ausschließlich im Auswertungspfad genutzte historische ALGO-Daten sowie weitere, hier ignorierte Märkte.
- annual.json ist der Auszug windows[90/180/365]["2.0"]["fixed"] aus year.json auf v12-lab155, Commit d2c59557bebe8054f7b848ef7e09532198c7f4f8 aus #2223.
- Im Verzeichnis vor dem Wiener Stichtag 01.01.2027 ausführen. Die Neuberechnung benötigt das ZIP. Die fünf Tests benötigen nur die eingecheckten Auszüge.

    python replay.py /pfad/zum/archiv.zip
    python -m unittest -q
