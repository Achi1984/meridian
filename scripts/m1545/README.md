# M15.41–45 · Liquidationsvolumen und Vorlauf

**Entscheidung vom 24.12.2026** · Keine Freigabe. Die bisherige Warnung reagiert selten vor einer gemeldeten Short-Liquidation. Die dynamische Positionsgröße senkt das Netto bei fast unverändertem maximalem Rückgang. Alle Rechnungen verwenden bekannte historische Fälle vor Dezember 2026. 2027 ist reserviert.

[Vorabplan #2489](https://github.com/Achi1984/meridian/issues/2489) · [Claude #2490](https://github.com/Achi1984/meridian/issues/2490) · [Marktdaten](https://github.com/Achi1984/meridian/actions/runs/51673740264) · [Bybit](https://github.com/Achi1984/meridian/actions/runs/51673853825)

## M15.41 · Gemeldete Ausführungen

[Volumen je Coin](volume.csv). In jeweils 14 vergleichbaren Stunden vor fünf Warnungen ergeben sich 12.547,15 USDT gegenüber 8.064,69 USDT unmittelbar zuvor. Nur TRUST und JCT steigen. Ohne diese beiden sinkt das Volumen. Median der coinweisen Differenzen −26,44 USDT je Stunde, exakter zweiseitiger Vorzeichentest p = 1. MOONSHOT fehlt ein lesbares Stundenpaar. Die 55 gegenüber 9 Meldungen aus M15.37 messen Häufigkeit.

[Schema der Liquidationen](https://www.cryptohftdata.com/docs/python-liquidations). Für Binance BUY wird die gemeldete ausgeführte Menge mit dem Durchschnittspreis multipliziert. Claude kontrolliert das Produkt unabhängig. USDT wird nicht in USD umgerechnet. Das Archiv enthält Stichproben, keine vollständige Börsensumme. Fehlende Stunden sind unbekannt. Von 54 Stunden aus sechs bekannten Warnungsumfeldern sind 43 lesbar.

## M15.42–43 · Zeitlicher Test

[Prüfzeitpunkte](events.csv) · [Auswertung](leads.csv). Pro 15-Minuten-Intervall mit positiver BUY-Ausführung zählt die erste Meldung nach Börsenzeit. Prüfschnitt exakt vor dem Ereignis, bei Kontrollen vor Intervallbeginn. Auswertung ab vier Stunden nach D30. Verwendet werden abgeschlossene Binance-Kerzen, OI vom letzten Viertelstundenraster minus 15 Minuten und das letzte bis dahin veröffentlichte OKX-Funding. Regel ab +5 % über drei Stunden, fallendem OI über drei Stunden und Funding höchstens null. Zusatzfilter über 50 % Taker-Kaufanteil am Quote-Umsatz der letzten vier abgeschlossenen Kerzen.

| Vorlauf | Warnung vor Ereignis | Warnung vor Kontrollintervall | Mit Käuferfilter vor Ereignis | Mit Käuferfilter vor Kontrolle |
|---|---:|---:|---:|---:|
| 15 min |2/39|8/108|2/39|6/108|
| 30 min |1/39|10/107|1/39|7/107|
| 60 min |2/39|8/105|2/39|7/105|

Die Treffer bleiben selten. Kontrollen ohne gemeldeten Zwangskauf können unbeobachtete Liquidationen enthalten. Die ausgewählten Umfelder liegen sechs Stunden vor bis drei Stunden nach bekannten Warnungen. Die Intervalle teilen Marktbewegungen und sind keine unabhängigen Fälle. Keine Aussage über die allgemeine Trefferquote oder die Vorhersage ganzer Squeeze-Episoden.

## M15.44 · Positionsgröße

[18 Kontoläufe](size_runs.csv) · [Einzeltrades](size_trades.csv) · [Volatilität](size_features.csv) · [Intervalle](size_intervals.csv). Alle 112 D30-Fälle aus M15.36, 5.000 USDT, vier Plätze, 10 % Nettostopp, gleicher bedingter Ausstieg. 96 logarithmische Viertelstundenrenditen bis 15 Minuten vor Einstieg. Nominal bis 1 % Stichprobenstreuung 250 USDT, darüber 2,5 geteilt durch die Streuung. Gleiche geplante Verlustobergrenze von 25 USDT, geringerer tatsächlicher Einsatz. Buchpreise für alle Größen konstant. Gleiche Gesamtsumme dient als nachträgliche Kontrolle.

| Regel | Summe Nominale | Netto | Max. Rückgang | Ohne beste 5 | Gesamtstress |
|---|---:|---:|---:|---:|---:|
| Fest |28.000,00|738,57|4,15 %|−81,15|−303,48|
| Dynamisch |26.400,54|667,17|4,15 %|−75,14|−301,30|
| Gleichmäßig bei gleicher Summe |26.400,54|696,38|3,92 %|−76,52|−293,62|

Dynamisch gegenüber gleichmäßig −0,111 USDT/Woche bei 95%-Intervall −0,500 bis +0,220. 5.000 gepaarte zirkuläre Vierwochenblöcke, Seed 1520. Gesamtstress ohne Einstiege 2025, 14 statt 7 Basispunkten je Seite plus 50 Basispunkte gegen den Stopp, danach Abzug der fünf besten positiven UTC-Einstiegswochen.

## M15.45 · Marktphasen und Handelsplätze

[Phasen](size_phases.csv). Nach BTC-Open von 31 bis einen Tag vor Einstieg und Grenzen ±5 % liegen die dynamischen Beiträge bei 110,20 USDT abwärts, 325,12 seitwärts und 231,85 aufwärts. Nur seitwärts übertrifft die dynamische Größe die feste, um 0,85 USDT.

[Preisprüfung](venues.csv). Nach HTTP 403 der Bybit-Kerzenabfrage wurden die letzten Trades jeder benötigten Viertelstunde aus öffentlichen Tagesdateien rekonstruiert. Bei 20 auswertbaren Warnungen erreicht Bybit 19-mal die 5%-Marke. PARTI liegt auch bei Binance knapp darunter, bei MOONSHOT fehlt ein Bybit-Schlusskurs. Das bestätigt die Preisbewegung auf einem weiteren Handelsplatz. Es prüft weder dessen Funding noch eine dort handelbare Rendite.

## Reproduktion

Python, NumPy und pandas. Eingaben aus M15.30 und M15.40. In einem separaten Archivordner mit jobs.csv und universe.csv unter Python 3.11 mit pyarrow 19.0.1 und zstandard 0.23.0 fetch45.py mit Indizes 0 bis 3 einmal ausführen, anschließend bybit.py. Fünf Dateien gegen archive.sha256 prüfen. Archive können sich ändern. Im Ordner scripts/m1545 ausführen.

    python run45.py .. ../raw1510 ../raw1530 ../raw1545
    python -m unittest discover
