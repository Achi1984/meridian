# Meridian M13.100 · Entscheidung nach 100 Entwicklungsschritten

24.12.2026 · [Vorabplan #2402](https://github.com/Achi1984/meridian/issues/2402) · [Claude #2403](https://github.com/Achi1984/meridian/issues/2403) · [Audit M13.01–95](AUDIT.md) · [Vergleichsbasis](../ok95/README.md)

**Der bisherige 50:50-Mix bleibt Forschungsreferenz.** Keine neue Variante erfüllt alle Kriterien. M13.99 reduziert den maximalen Rückgang bei geringerem Einsatz. Ein zuverlässiger Frühindikator für Short-Squeezes fehlt. Keine Übernahme, keine neuen Vorwärtstests, kein Eingriff in den Betrieb. 2027 bleibt reserviert.

## M13.96 · Welche Merkmale hatten Gewinner vor dem Einstieg?

158 historische Shorts am siebten Tag nach dem jeweiligen Listing, 01.12.2021 bis 30.11.2026 UTC. Nur das bereits ausgewählte neutrale BTC-Band von ±5 %. Identische Symbole auf verschiedenen Börsen zählen als getrennte Positionen. 79 Positionen erzielten nach Kosten ein positives Ergebnis, 79 lagen bei oder unter null.

| Merkmal vor dem Einstieg, Median | Gewinner | Übrige | Beobachtungen |
|---|---:|---:|---:|
| Minutenumsatz der letzten fünf Minuten | 33.028 USDT | 22.101 USDT | 158 |
| Umsatzverhältnis der letzten 5 zu den vorigen 55 Minuten | 0,994 | 0,926 | 158 |
| Realisierte Stundenvolatilität | 1,46 % | 1,80 % | 158 |
| Summe Fundingraten über 24 Stunden | +0,03 % | +0,03 % | 158 |
| BTC-Bewegung D−31 bis D−1 | +0,052 % | +0,032 % | 158 |
| Änderung des Open Interest am Vortag, nur Binance | +0,34 % | +1,09 % | 117 |
| Kleinere Buchseite im 1-%-Band am Vortag, nur Binance | 158.322 USDT | 87.358 USDT | 111 |

[Profile und Zeitabschnitte](profiles.csv). Der Umsatz war sowohl bis 2024 als auch ab 2025 bei den Gewinnern höher, die Volatilität niedriger. Für die verwendete kleinere Buchseite lag die AUC bis 2024 bei 0,50 und danach bei 0,66. Der Vortagswert belegt keine Ausführbarkeit beim Einstieg.

## M13.97 · Was konnte man vorher erkennen?

Wir verfolgen für jede Position alle 7.201 Minuten-Eröffnungspreise bis einschließlich Stunde 120, auch nach einem früheren Ausstieg. Claude klassifizierte alle Verläufe separat mit denselben Grenzwerten. Bei der Auswertung bleiben die tatsächlichen simulierten Stopp- und Teilkaufregeln des Basismodells erhalten. Die spätere Kursklasse ist ausschließlich eine Ergebnisvariable.

| Erste erreichte Schwelle | Anzahl | Gewinntrades | Netto in USDT |
|---|---:|---:|---:|
| −10 % zuerst | 96 | 72 | +229,63 |
| +10 % zuerst und am Ende mindestens +10 % | 16 | 0 | −32,16 |
| +10 % zuerst und am Ende unter +10 % | 34 | 0 | −68,55 |
| Keine Schwelle | 12 | 7 | +0,33 |

[Verläufe](paths.csv). Bei 50 Anstiegen um mindestens 10 % vor einem entsprechenden Rückgang verlor die Short-Strategie jedes Mal. Der 10-%-Stopp erklärt diesen Zusammenhang mit. Ein späterer Rücklauf unter +10 % bedeutet weder einen Rückgang unter den Einstieg noch einen nachträglichen Gewinn. Minutenhochs können schon vor einem solchen Minutenopen einen Stopp auslösen. Die Aufwärtsklasse ist eine Näherung für Squeeze-Risiko. Belege über erzwungene Eindeckungen liegen nicht vor.

### Jährliche Prognoseprüfung

[Ergebnisse](scores.csv) · [Einzelprognosen](predictions.csv). Feste lineare Ridge-Regression mit binärem Ziel, Strafgewicht 1 und unbestraftem Achsenabschnitt. Die Scores dienen nur zur Rangfolge. Fünf auf beiden Börsen verfügbare Merkmale aus der Tabelle, Umsatz als log(1+x). Standardisierung anhand des Trainingsfensters. Nur Vorjahre mit vor dem Jahreswechsel abgelaufenen 120 Stunden. Symbole des jeweiligen Testjahres sind vom Training ausgeschlossen. Das nutzt die rückblickende Kenntnis der Testzusammensetzung und ist keine laufende Handelssimulation. Keine Anpassung an die Testergebnisse.

Die AUC beschreibt, wie oft das Modell einem positiven Fall einen höheren Wert als einem negativen gibt. Gleichstände zählen halb. 0,50 entspricht zufälliger Rangfolge. Die Gesamtspalte vergleicht auch Scores verschiedener Jahresmodelle.

| Ziel | 2024 | 2025 | 2026 | Zusammen |
|---|---:|---:|---:|---:|
| Nettogewinn | 0,692 | 0,599 | 0,284 | 0,585 bei 135 Fällen |
| −10 % zuerst gegen +10 % zuerst | 0,718 | 0,477 | 0,292 | 0,514 bei 125 Fällen |
| Anhaltender Anstieg gegen Rücklauf | 0,771 | 0,300 | 1,000 | 0,503 bei 41 Fällen |

2026 gab es nur 19 Trades und sechs Aufwärtsfälle, davon zwei anhaltende Anstiege. Das perfekte Teilergebnis ist zu klein für eine belastbare Aussage. Im ersten Training für diese Klasse gab es nur einen positiven Fall. Die beobachteten Unterschiede rechtfertigen keinen neuen Einstiegsfilter.

## M13.98 und M13.99 · Risiko und Ertrag

[Ergebnisse](results.csv) · [Veränderte Trades](changes.csv). 500 USDT je Börse. Standard 10 Basispunkte je Seite. Stress 20 Basispunkte je Seite abzüglich der fünf höchsten positiven Summen nach UTC-Einstiegswoche im jeweiligen teureren Lauf. Rückgang aus Minutenbewertungen vor Wochenabzug. Die Beträge gelten für das ganze Untersuchungsfenster. Keine Wiederanlage.

| Modell | Trades | Netto | Rückgang | Netto 20 bp | Rückgang 20 bp | Stress | Netto 2026 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Basis | 158 | 129,24 | 2,05 % | 121,65 | 1,93 % | 37,66 | 7,91 |
| M13.98 | 156 | 113,98 | 2,08 % | 106,88 | 1,96 % | 41,34 | 11,14 |
| M13.99 | 138 | 120,43 | 1,59 % | 113,41 | 1,48 % | 40,57 | 1,91 |

**M13.98** begrenzt konkurrierende Einstiege je Symbol auf 25 USDT gemeinsames Nominal. Gleichzeitig eintreffende Aufträge teilen das Budget proportional. Spätere nutzen nur den Rest nach bereits erfolgten Teilrückkäufen. Bestehende Einzelpositionen werden nie zwangsweise verkleinert. Die nominalen 2,50 USDT am 10-%-Stopp sind keine garantierte Verlustgrenze. Zwei Einstiege entfallen, 15 werden verkleinert. Der Nettoabstand von −15,26 USDT hängt an NEIROETH mit −15,39 USDT. Ohne diesen Beitrag läge der Unterschied bei rund +0,13 USDT. Das ist eine nachträgliche Zerlegung.

**M13.99** kombiniert die unveränderte Umsatz- und Volatilitätsgröße aus M13.93 mit der Funding-Sperre aus M13.94. Sieben Trades entfallen wegen der Größe, 13 wegen Funding. Das kumulierte Einstiegsnominal sinkt von 2.995,61 auf 2.342,15 USDT. Der kleinere Rückgang geht mit weniger eingesetztem Kapital einher. Der Vergleich belegt keinen Vorteil bei identischem Risiko.

## M13.100 · Freigabe und nächste Entscheidung

Beide Varianten verbessern den Stresswert und verfehlen das höhere Standardnetto. M13.98 verfehlt auch die Vorgabe zum Rückgang. Die [Testfamilie](family.csv) umfasst 134 frühere und zwei neue Ertragstests. Einseitiger Test der Wochensummen gegen null, 20.000 Bootstrap-Ziehungen in Vierwochenblöcken. Nach Holm betragen die p-Werte 0,472 und 1,000. Die drei Klassifikationsdiagnosen sind keine zusätzlichen Ertragstests. Weder ein Mehrertrag gegenüber der Basis noch die Verlässlichkeit der Klassifikatoren lässt sich aus diesen p-Werten ableiten.

Der [Rückblick](AUDIT.md) fasst die 19 früheren Blöcke zusammen. Priorität haben nun belegbare Ordergrenzen, Markpreise und Ausführungsdaten. M13.99 bleibt ein Vergleichsfall für geringeres Risiko. Die fehlenden Nachweise und die wiederholte Verwendung derselben historischen Daten sprechen gegen eine Freigabe.

### Reproduktion

Mit den archivierten Eingaben der Vorgänger im Ordner ok100 ausführen. Die beiden Paneldateien enthalten Merkmale, spätere Klassen und das Netto aus der Basis. Die Ergebnisprüfung benötigt die erzeugten CSV-Dateien.

```sh
python study100.py
python -m unittest discover
python -m unittest discover -s independent100
```
