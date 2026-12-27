# M21.81–90 · RE134 als Kern

[RE134 aus #2898](https://github.com/Achi1984/meridian/pull/2898) reduziert die gestufte ETF-Quote um 25 Prozentpunkte, mindestens verbleiben 25 %. Der ETF-Anteil verteilt sich auf SPY, QQQ und GLD. Für BTC gilt der Trendtest des Vortags gegenüber 200 Tagen. Die BTC-Position bleibt auf den kleineren Wert aus 5 % des Kernkontos und 5 % seines Startwerts begrenzt. Die interne Reserve folgt dem bisherigen Zinsmodell mit 0,5 Prozentpunkten Abschlag und Untergrenze null.

Jede Simulation startet einmalig mit 1.000 bzw. 600 USD. Für 600 USD entsprechen 30 USD dem BTC-Startbudget. Die ETF-Gebühr bleibt bei 0,35 USD plus 0,03 % je Ausführung, BTC kostet 0,10 % des Umsatzes. Der Stressfall verdoppelt alle Kosten. Um die unveränderte historische Berechnung nutzen zu können, wird die fixe Ordergebühr für die 600-USD-Rechnung intern durch 0,6 geteilt und anschließend der gesamte Kontowert mit 0,6 multipliziert. Eine separate Kontrollrechnung mit direkt eingesetzten 600 USD und 30 USD BTC-Budget wich bei keinem Tageswert um mehr als 0,000000000004 USD ab.

| Kern allein bis Fensterende | 1.000 USD Start | 600 USD Start |
|---|---:|---:|
| 2016–2019, erste Eröffnung, normal | 1.533,34 | 910,67 |
| 2016–2019, zweite Eröffnung, doppelt | 1.501,61 | 882,33 |
| 2020 bis November 2026, erste Eröffnung, normal | 1.883,57 | 1.108,69 |
| 2020 bis November 2026, zweite Eröffnung, doppelt | 1.837,57 | 1.060,28 |

ETF-Eröffnung, ETF-Schluss und BTC-Tageswerte sind zeitversetzt. Der Kern behält seine historische BTC-Reihe mit Übergang am 22.05.2026 zur Coinbase-Fortsetzung. Der Satellit nutzt die separate Coinbase-Reihe von M21.01–50. Die gemeinsame Bewertung lässt den 04.09.2020 wegen der fehlenden Satellitenbeobachtung aus. Die ursprüngliche RE134-Berechnung auf ihren 1.006 bzw. 1.737 US-Handelstagen bleibt erhalten.

## Kontrolle und Wiederholung

Vor der neuen Auswertung prüft core81.py alle acht ursprünglichen Fälle einschließlich des älteren Fensters ab 2015 gegen die archivierte scores.csv. Verglichen werden Nettogewinn, Jahresrendite, maximaler Rückgang, Calmar, Volatilität, Wochenstress, Gebühren, Auftragszahl und Überträge. Alle Abweichungen liegen unter 0,000001 in den jeweiligen Einheiten. Die neue Auswertung beginnt im ersten Fenster 2016 mit einem frischen Konto.

In einem eigenen Python-3.11-Prozess mit pandas, NumPy und PyArrow ausführen. DATA verweist auf das vollständige eingefrorene Verzeichnis research/re131140 mit den lokalen historischen Eingaben und benachbarten RE-Modulen. OUT ist ein vorhandenes temporäres Verzeichnis. core.csv enthält Kontowerte in USD. Die Spalten lag 2 und 3 entsprechen der ersten und zweiten US-Eröffnung des Kerns.

```sh
python core81.py "$DATA" "$OUT"
python -m unittest test_core81
```
