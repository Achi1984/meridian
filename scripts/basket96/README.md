# Meridian V12.91–96 · Reversal

[Sechs Monate](six/RESULTS.md) · [Datenquellen und Prüfsummen](six/manifest.json) · [OKX-Kontrolle](okx/RESULTS.md) · [Dashboard](https://github.com/Achi1984/meridian/blob/v12-reversal-board/Dashboard.md)

## Betrieb ab 21.12.2026 um 13:45 Uhr Wien

- V12.91 · [ALGO 480 Minuten](https://github.com/Achi1984/meridian/tree/v12-algo-480) eigener Vorwärtstest mit 1.000 virtuellen USDT. Das private Modul verwendet dieselbe Einstiegsregel und dieselben 24-Stunden-Vergleiche wie die anderen 480er.
- V12.92 · [Portfolio](https://github.com/Achi1984/meridian/tree/v12-portfolio-5000) auf bestätigten Viertelstunden von OKX. Ein gemeinsames virtuelles Kapital von 5.000 USDT für ALGO, ICP, ENA, LTC und ETC. Je Coin höchstens eine Long-Position über acht Stunden ohne vorzeitigen Stop. Verfügbares Kapital begrenzt den Einstieg inklusive Kosten auf maximal 1.000 USDT nominal. Bei zeitgleichen Signalen hat das höchste relative Volumen Vorrang. Funding nach Einstieg bis einschließlich Ausstieg kann freie Mittel vorübergehend negativ machen und neue Einstiege sperren. Keine Live-Orders.
- V12.93 · Volumen relativ zum Median der vorangehenden 96 Kerzen. Adaptive Vergleichsgröße 500 unter dem Zweifachen, 750 ab dem Zweifachen und 1.000 ab dem Dreifachen.
- V12.94 · BTC-Filter sperrt nach mehr als 1 % Verlust in vier Stunden. Korrelationsfilter sperrt bei Pearson-Korrelation ab 0,75 zu einem gehaltenen Coin oder undefinierter Korrelation über 96 abgeschlossene Viertelstundenrenditen. Alle vier Alternativen einschließlich Kombination sind getrennte Modellrechnungen bei 480 Minuten. Sie teilen keine Buchungen mit der festen Basis. Bei fehlgeschlagener Vergleichsrechnung diese ab dem letzten gültigen Stand gesondert prüfen.
- V12.95 · Binance USD-M Juni bis November 2026 mit zwei Tagen Vorlauf. Die ENA-Abrechnung vom 24. Juni um 04 Uhr UTC fehlt im Archiv. Kein Kandidat der 60 Auswertungen überspannt die Lücke. Die Sperre dient nur der Datenqualität im historischen Test. Keine Nullrate ergänzt. Die separate OKX-Kontrolle basiert auf Archiv 17409008188. Märkte und Zeiträume unterscheiden sich. Die Coin-Auswahl erfolgte rückblickend. Keine unabhängige Bestätigung.
- V12.96 · Automatische Rangliste nach realisiertem Netto mit Abschlüssen und aktuellen Daten. Das Portfolio wird separat dargestellt. Die 14 Einzelkonten und vier Modellrechnungen dürfen nicht zum Portfolio addiert werden.

Bei einem STOP im jeweiligen Kontozweig wird die Veröffentlichung gesperrt. Der nächste Lauf verarbeitet fehlende Kerzen anhand des gespeicherten Zustands. Widersprüchliche Kurs- und Fundingdaten erfordern Prüfung vor dem Wiederanlauf. Das Dashboard alarmiert bei fehlendem oder veraltetem Stand und bei zwei erfolglosen Planläufen.

## Reproduktion

Mit dem GitHub-Workflow history96.yml oder im Repository mit Python 3 und einem leeren Zielordner.

```sh
export PYTHONPATH=scripts/basket96:scripts/monitor84:scripts/reversal480:scripts/lab90:scripts/reversal240:scripts:scripts/v12
python3 -m unittest discover -s scripts/basket96
python3 scripts/basket96/archive96.py historical
python3 scripts/basket96/backtest96.py historical results
python3 scripts/basket96/backtest96.py final.zip okx-results
```
