# GB01–15 | Volumenausbrüche

[Vorabplan #2878](https://github.com/Achi1984/meridian/issues/2878). Isolierte Forschung. Keine Freigabe. Daten bis November 2026 und ein getrenntes Dezember-Ereignis. Keine Parametersuche.

| Test | Trades | Treffer netto | Ende aus 1.000 USDT | maximaler Rückgang an Ausstiegen |
|---|---:|---:|---:|---:|
| [GB01–02, 48 h](event.json) | 23 | 60,87 % | 1.095,30 | 6,58 % |
| [GB03, 2024 bis Nov. 2026](history.json) | 6.921 | 45,72 % | 0,0107 | 99,999 % |
| [GB04, Top 100 Nov. 2026](top.json) | 223 | 42,15 % | 528,31 | 47,26 % |
| Nur Shorts, Top 100 | 192 | 51,56 % | 1.073,36 | 20,63 % |

## Rekonstruktion

Binance USD-M als Vergleichsbörse. BCH, ONDO, OP. Fenster 21.12.2026 01:30 bis 23.12. 01:30 UTC exklusiv. [Rechnung](claim_result.json) mit 20×, voller Reinvestition und 4 Basispunkten pro Seite reproduziert 11.654,38 USD einschließlich 586,04 USD Gebühren. Trade 9 als Verlust angenommen. Die Richtungsliste ist eine mathematische Möglichkeit. Das Originaljournal fehlt.

203 Signale mit nachfolgendem Einstiegskurs, 14 Ziele, acht Stopps und eine Schlussbewertung im [Einplatzkonto](event_trades.csv). ONDO am 22.12. 22:25 UTC schloss bei 0,1623 über 0,1618 bei 2,564× Volumen. Ziel um 22:29 erreicht. Der BCH-Long von 22:24 bis 22:32 blockierte ONDO und verlor. Zeitspalten sind UTC-Minuten seit Unix-Epoche. Die Signalminute bezeichnet die Eröffnung der abgeschlossenen Kerze.

## Ausführung und Kosten

Schluss strikt außerhalb der vorherigen 15 Minuten, Volumen mindestens 2,5× Mittel der vorherigen 30 Minuten, BTC-Schluss gegen vor 15 Minuten gleichgerichtet oder neutral. Einstieg zur nächsten Eröffnung. Ein Platz zu 100 % des jeweils verbleibenden Kapitals. Bei Gleichstand alphabetisch. Stop 1,5 % vor Ziel 1,8 % bei derselben Kerze. Schlechtere Stop-Eröffnung zählt. Keine Ausführung nach Datenende. Letzte offene Position zum Schluss bewertet.

GB05 modelliert je Seite 5 bp Gebühr, 1 bp halben Spread, 2 bp Slippage auf Ein- und Ausstiegswert. Annahmen, kein individuelles Gebührenprofil oder Orderbuch-Replay. Historische Fundingraten mit vorherigem Minutenschluss als Markpreis-Näherung, Eintrittsminute ausgenommen, Austrittsminute inklusive. Vor erstem Funding kein Einstieg. Keine Mindestmengen, Rundung, Latenz, Liquidationssimulation oder Intrabar-Drawdowns. Kleinstbeträge sind mathematische Restwerte. 0,839 bp brutto pro Trade im Langtest reichen selbst bei nur 4 bp Gebühr je Seite nicht. Dann verbleiben ohne Funding 2,76 USDT.

[Stresstests](stress.json) erhöhen Reibung und belastendes Funding, lassen Gutschriften unverändert. Ohne beste fünf werden die betreffenden Nettorenditen entfernt. Ohne besten Coin wird die Platzvergabe wiederholt. Top-100-Short endet bei doppelten Kosten mit 785,98 und ohne die besten fünf mit 987,96 USDT.

GB04 ist ein Querschnitt für einen Monat. Vorperiodenumsatz aus Oktober 2026, 934 geprüfte USDT-Symbole außer BTC, 762 mit positivem Umsatz, 43 fehlende Archive (404). Nur Typ COIN nach späterer Börsenklassifikation, daher mögliche Auswahlverzerrung. Keine Lücke bei den 100 verwendeten Symbolen festgestellt, die Klassifikation ist historisch nicht garantiert. [Eingefrorene Auswahl](coins.json).

## Einzelkontrollen

GB06–12 jeweils einzeln. Ohne BTC −15,25 bp je Trade, mit aggressivem Volumenanteil in Signalrichtung über 50 % −14,07 bp, Stop auf Einstieg ab der Kerze nach +1 % −16,36 bp. Basis −15,17 bp. 32,63 % der auswertbaren Einstiege schlossen fünf Minuten nach dem Signal wieder auf der falschen Seite des Ausbruchsniveaus, auch bei bereits geschlossenen Positionen. BTC-Richtung über 24 h bei Einstieg als Gruppierung, fehlender Vorlauf bleibt unklassifiziert. Beide Richtungen negativ. Hebel 2, 3, 5 und 10 nur lineare Sensitivität je Trade, keine Marginprognose.

GB08 im Ereignisfenster mit steigendem Open Interest gegenüber dem vorigen 5-Minuten-Snapshot bei 14 Trades 1.065,70 USDT. Alle neun Liquidationsarchive fehlten. liquidations.py verlangt externe vollständige Daten mit s,minute,side,usdt und bestätigter coverage.json pro Symbol. Fehlende Daten sind kein Nullsignal.

## GB13–15

[Auswertung](validation.json) aus den täglichen Ergebnissen von RE103, RE121, RE124 und RE126 in [#2877](https://github.com/Achi1984/meridian/pull/2877), Basis, erste Eröffnung. Abgleich aller acht Endwerte auf einen Cent. 2015–19 für Auswahl, 2020 bis November 2026 zur Diagnose. Bereits erforschte Zeiträume. DSR-Näherung auf Tagesrenditen gegen null mit 41 bzw. 130 angenommenen unabhängigen Versuchen, Streuung der vier Sharpes mindestens Nullmodell-Standardfehler. Keine vollständige Versuchshistorie oder Korrektur serieller Abhängigkeit. RE126 erreicht 0,869 bzw. 0,762. Kein Rückgang über zwei kombinierte Standardfehler. Korrelationen von 0,888 bis 0,99992. Nach Sharpe sortiert bleibt bei der Schwelle 0,7 nur RE126 für die inverse Volatilitätsgewichtung. Rein diagnostisch, keine Kapitalzuteilung.

## Reproduktion

Python 3.12, pandas 2.2, numpy, curl. Im Forschungsordner mit leerem data-Verzeichnis ausführen.

```sh
python -m unittest -q test_gb
python archive.py
python extra.py
python top.py
python study.py event top history
python stress.py
python claim_audit.py
python liquidations.py
```

Binance Public Data und fapi Funding-Historie. Nur lokal selbst erzeugte Pickles verwenden. Optionale Neuberechnung der Auswahl über rank.py und coins.py mit einer Binance USD-M exchangeInfo-Kopie als info.json. Die mitgelieferte Auswahl hat für den Vergleich Vorrang.

Für GB13–15 prior.py aus dem Verzeichnis research/re121130 des in prior.py vermerkten Commits starten. Preise und btc.csv gemäß RE81, rates.csv aus RE76, FRED CBBTCUSD vom 22.05. bis 30.11.2026 als coinbase.csv, pyarrow erforderlich. prior.csv in diesen Ordner kopieren und python validate.py ausführen.

Optionaler Gegencheck über check.py mit signal.py aus #2883 (f818f9f) als refsignal, cost.py aus #2882 (cca9a76) als refcost und claim.py aus Claude-Lauf 52080526653 auf PYTHONPATH. Claudes erster Startwert war falsch und wird explizit auf 150,40 korrigiert. 8.640 Signal- und 7.167 Kostenvergleiche stimmten überein.
