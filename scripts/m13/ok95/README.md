# M13.91–95 · Welche Schutzregeln helfen dem Börsenmix?

24.12.2026 · [Vorabplan #2399](https://github.com/Achi1984/meridian/issues/2399) · [Claude-Gegenrechnung #2400](https://github.com/Achi1984/meridian/issues/2400) · [Basis M13.90](../ok90/README.md)

**Entscheidung** — Keine der fünf Varianten erreicht alle vorab festgelegten Ziele. Der bestehende 50:50-Mix bleibt die Forschungsreferenz. Kein neuer Bot oder Vorwärtstest und keine Umstellung. 2027 bleibt reserviert.

## Ergebnisse auf derselben Ausgangsstichprobe

D7-Shorts vom 01.12.2021 bis 30.11.2026 UTC. Je 500 USDT Modellkapital bei Binance und OKX. Die Zielgrößen der Basis bleiben eingefroren. Frei werdendes Kapital wird weder umverteilt noch neu angelegt. Beträge in USDT über das ganze Fenster, 2026 separat bis Ende November. Standardkosten 10 Basispunkte je Seite. Stress kombiniert 20 Basispunkte je Seite mit dem Abzug der fünf höchsten positiven Summen nach UTC-Einstiegswoche im teureren Lauf. Rückgang jeweils aus Minutenbewertungen vor dem Wochenabzug.

| Regel | Trades | Netto | Netto 2026 | Max. Rückgang | Netto 20 bp | Rückgang 20 bp | Stress |
|---|---:|---:|---:|---:|---:|---:|---:|
| Basis | 158 | 129,24 | 7,91 | 2,05 % | 121,65 | 1,93 % | 37,66 |
| 91 Volumen | 144 | 114,01 | 4,28 | 2,07 % | 106,87 | 1,95 % | 29,39 |
| 92 Ein Short pro Symbol | 146 | 117,19 | 12,21 | 2,08 % | 110,07 | 1,96 % | 41,75 |
| 93 Positionsgröße | 151 | 124,25 | 4,70 | 1,70 % | 116,80 | 1,60 % | 40,70 |
| 94 Funding | 143 | 126,84 | 5,12 | 1,93 % | 119,57 | 1,82 % | 42,67 |
| 95 Kombination | 114 | 103,24 | 4,40 | 1,62 % | 97,04 | 1,51 % | 40,42 |

[Gesamtergebnisse](results.csv) · [Beiträge je Prüfgrund](changes.csv) · [Ausgeschlossene Positionen der beiden Haupttests](skipped.csv)

## M13.91 · Umsatzrückgang und verfügbare Liquidität

Wir vergleichen die Umsatzmediane der letzten fünf und der davorliegenden 55 abgeschlossenen Minuten. Der jüngste Median muss mindestens die Hälfte des älteren erreichen. Die geplante gerundete Position darf 1 % des jüngsten Medians nicht übersteigen. Das prüft Umsatz als Näherung für Handelbarkeit. Die Tiefe des Orderbuchs beim Einstieg ist weiter offen.

14 abgelehnte Trades, je sieben Gewinner und Verlierer. Zwölf scheiterten nur am Umsatzrückgang, obwohl sie klein genug gewesen wären. Sie hätten zusammen 16,47 USDT eingebracht. ONDO und RPL verletzten beide Grenzen und verloren zusammen 1,24 USDT. Kein Trade scheiterte ausschließlich am Größenlimit. NEIROETH und CATI allein trugen 17,44 USDT zum ausgelassenen Gewinn bei. Die starre Sperre bei nachlassendem Umsatz hat hier weder Netto noch Rückgang verbessert.

## M13.92 · Überschneidungen

Je Symbol bleibt der erste akzeptierte Short bis zum Ausstieg allein offen. Bei gleichem Start gewinnt der höhere Fünf-Minuten-Median, danach Binance. Ein Ausstieg zur Einstiegsminute gibt den Platz frei. Abgewiesene Trades verlängern die Sperre nicht. Die Auswahl wurde mit Claudes unabhängiger Implementierung abgeglichen.

Die zwölf ausgelassenen Positionen enthalten sechs Gewinne und sechs Verluste. Bei neun zeitgleichen Signalen entfiel jedes Mal die OKX-Seite, zusammen +18,05 USDT. Bei drei späteren Einstiegen entfielen HOME, GRVT und DOS, zusammen −6,00 USDT. Allein GRVT und DOS erklären die Verbesserung von 4,30 USDT im Jahr 2026. Die maximale Zahl offener Positionen fiel von fünf auf vier und das höchste Bruttonominal von 76,56 auf 67,05 USDT. Der maximale Rückgang stieg leicht. Der Unterschied zwischen gleichzeitigen und späteren Signalen ist eine nachträgliche Beobachtung anhand weniger Fälle.

## M13.93 · Kleinere Positionen

Zuerst begrenzen wir den Zielwert auf 1 % des jüngsten Umsatzmedians. Danach reduzieren wir ihn bei mehr als 2 % realisierter Stundenvolatilität proportional mit dem Faktor 0,02 geteilt durch Volatilität. Diese entspricht der Quadratwurzel aus der Summe von 59 quadrierten logarithmischen Renditen der 60 vorherigen Minutenschlüsse. Anschließend gelten die bisherigen Rundungs- und Rückkaufregeln. Sieben Einstiege entfallen. Die Summe der Einstiegsnominale sinkt von 2.995,61 auf 2.560,31 USDT. Der geringere Rückgang geht mit geringerer Exposition einher.

## M13.94 · Vorhergesagte Funding-Belastung

Die Summe der Fundingraten über die letzten 24 Stunden vor Einstieg dient als einfache Prognose für den folgenden Tag. Bei einem erwarteten Short-Beitrag von −0,5 % oder schlechter oder bei fehlenden Daten entfällt der Einstieg. Vergleich mit dem modellierten tatsächlichen Funding je ursprünglichem Nominal bis zum früheren Zeitpunkt von Ausstieg und 24 Stunden, inklusive Teilrückkäufen.

[Prognoseprüfung](funding.csv) — Bei 118 Positionen mit mindestens 24 Stunden Laufzeit erkannte die Regel acht von zehn hohen Belastungen. Von elf Warnungen trafen acht zu. Weitere 40 Positionen endeten früher. Dort erkannte die Regel keinen der zwei hohen Kostenfälle. Insgesamt verzichtete sie auf 15 Einstiege. Der höhere Stressertrag geht mit 2,40 USDT weniger Netto im Standardlauf einher.

## M13.95 · Gemeinsame Prüfung

Die Kombination prüft Volumen auf der Basismenge, berechnet Größe und Rundung neu und prüft dann Funding und Überschneidungen. Nur der erste Ablehnungsgrund zählt. 14 Positionen entfallen wegen des Volumens, sieben wegen der Größe, 13 wegen Funding und zehn wegen Überschneidung. Die Kombination senkt das höchste offene Bruttonominal auf 59,20 USDT und den Rückgang auf 1,62 %. Sie kostet 26,01 USDT Netto gegenüber der Basis.

Die vorab festgelegten Kriterien verlangen höheres Standardnetto, höheren Stressertrag und keinen höheren maximalen Rückgang in beiden Kostenläufen. Schon beim Standardnetto scheitern alle fünf Varianten. Die [134 Tests](family.csv) enthalten fünf neue einseitige Tests der wöchentlichen Gesamtergebnisse gegen null mit 20.000 Bootstrap-Ziehungen in Vierwochenblöcken. Kleinster neuer Holm-korrigierter p-Wert 0,545. Damit fehlt auch ein statistischer Nachweis auf dem 5-%-Niveau. Das Verfahren prüft keine direkte Überlegenheit gegenüber der Basis.

## Daten und Reproduktion

[Historischer Abruf](https://github.com/Achi1984/meridian/actions/runs/51592857362) auf separatem Quellenzweig, ohne Zeitplan. [Rohübersicht](pre95.csv) für 158 Einstiege. Der einzelne Monatsabruf für PARTI auf OKX zum 01.04.2025 enthielt keine vollständige Vorstunde. Für alle OKX-Fälle verwendet die Endrechnung die 60 vorherigen Schlusskurse aus dem über Monatsgrenzen gesammelten M13.65-Archiv mit Prüfsummen. Wo beide Quellen vorliegen, muss die Volatilität übereinstimmen. Der erste Lauf mit der Datenlücke ist verworfen. Die Regeln blieben gleich. Mengenfilter, exakte Ausführungen und einzelne Funding-Markpreise beruhen weiterhin auf den Näherungen der Vorgänger. Die Historie wurde bereits mehrfach untersucht.

Im Ordner ok95 mit archivierten Eingaben der Vorgänger ausführen. Die Dateien detail00 bis detail10 enthalten auch die abgewiesenen Signale mit der jeweiligen Modellreferenz. Bei abgewiesenen Signalen ist net null. Die Spalte actual dient der Funding-Diagnose und fließt nicht in die Auswahl ein.

```sh
python study95.py
python attribution95.py
python -m unittest discover
python -m unittest discover -s independent95
```
