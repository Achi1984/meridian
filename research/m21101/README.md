# M21.101–150 · Was bringt eine gestaffelte Ausführung?

**Im historischen Vergleich kostet die Staffel in allen 16 Fällen Ertrag.** Auch eine vollständige Ausführung am zweiten Tag fällt jedes Mal hinter den ersten Tag zurück. Der bisherige Einmalkauf bleibt deshalb die Kontrolle. Er erfüllt vier von 16 Fällen, alle mit demselben Signalabstand im jüngeren Zeitraum. Keine Aktivierung.

[Vorabplan #2980](https://github.com/Achi1984/meridian/issues/2980) auf [M21.51–100](../m2151/README.md). Je Fenster 600 USD im RE134-Kern und 400 USD im Satelliten, keine Überträge. USD-Tagesbewertungen von BTC, GLD, QQQ und SPY. Januar 2016 bis Dezember 2019 sowie Januar 2020 bis November 2026. Keine Parametersuche. 2027 ist gesperrt.

## 101–110 · Welcher Zeitpunkt macht den Unterschied?

In der Vorstudie änderten sich Signal und Ausführung des Kerns gleichzeitig. Jetzt variieren wir drei Faktoren unabhängig voneinander. Der Kern handelt an der ersten oder zweiten US-Eröffnung. Das Satellitensignal verwendet Daten bis zwei oder drei gemeinsame Handelstage vor dem ersten Monatswert. Der Satellit handelt am ersten oder zweiten gemeinsamen Tageswert mit dem gleichen vorab eingefrorenen Ziel.

[Endwertunterschiede](effects.csv) in USD nach Kosten. Die ersten drei Spalten mitteln jeweils die Beträge der vier paarweisen Unterschiede bei sonst identischen Einstellungen. Sie sind nicht addierbar. Die letzten beiden Spalten zerlegen die ursprüngliche Änderung mit Vorzeichen bei unverändertem ersten Ausführungstag des Satelliten.

| Fenster und Kosten | Kern absolut | Signal absolut | Ausführung Satellit absolut | Kernbeitrag | Signalbeitrag |
|---|---:|---:|---:|---:|---:|
| Früh einfach | 3,31 | 65,79 | 51,57 | −3,31 | −69,13 |
| Früh doppelt | 3,30 | 63,53 | 49,86 | −3,30 | −66,75 |
| Spät einfach | 8,54 | 359,85 | 235,39 | +8,54 | +398,73 |
| Spät doppelt | 9,21 | 347,88 | 223,93 | +9,21 | +385,83 |

Im jüngeren Basisfall erklärt der ältere Signalstand rund 98 % der ursprünglichen Differenz von 407,27 USD. Im früheren Fenster wirkt derselbe Wechsel negativ. Der günstigere Zeitpunkt wird nicht nachträglich gewählt.

## 111–120 · Drei Teildepots

Drei eigenständige Teildepots starten mit je einem Drittel der 400 USD. Eines handelt am ersten, eines am zweiten und eines am dritten gemeinsamen Handelstag. Auch Verkäufe erfolgen gestaffelt. Bis zum eigenen Termin bleibt die bisherige Position bestehen. Die Anteile können auseinanderlaufen. Am Ende des Fensters werden alle Positionen verkauft.

[Kostenzerlegung](staging.csv) für 2020 bis November 2026 bei zweitägigem Signalabstand und einfachen Kosten. Der Satellit erreicht am ersten Tag 867,04 USD Endwert. Die Staffel erreicht 631,37 USD. Bei gedrittelten Fixgebühren je Teildepot wären es 745,54 USD. Diese rechnerische Kontrolle entspricht dem Durchschnitt dreier voller 400-USD-Konten an Tag 1, 2 und 3. Sie ist kein verfügbares Gebührenangebot.

- Der Ausführungszeitpunkt vermindert den Endwert um 121,50 USD.
- Der Effekt der vollen Fixgebühren einschließlich veränderter Folgegrößen beträgt weitere 114,17 USD. Die tatsächlich verbuchten Kosten betragen 114,23 USD bei der Staffel und 47,02 USD bei einem Termin.
- Früh hätte eine Staffel bei gedrittelter Fixgebühr leicht geholfen. Mit voller Fixgebühr bleibt sie bei beiden Signalabständen und Kostenstufen im Rückstand.

Modellkosten je Seite wie in M21.51. BTC 0,10 % des Umsatzes, ETFs 0,03 % plus 0,35 USD je Order. Der Stressfall verdoppelt alle Kosten. Tageswerte sind zeitversetzt und keine garantierten Ausführungspreise. Es werden weder Kredit noch Leerverkäufe genutzt.

## 121–130 · Wie stabil ist die Marktauswahl?

[Entscheidungen](decisions.csv) und [Gruppen](stability.csv). Stabil bedeutet, dass beide Signalabstände denselben Markt oder beide Cash ergeben. Die Positionsgröße darf abweichen. Ein Wechsel ist der Übergang in einen anderen investierten Markt, einschließlich eines Wiedereinstiegs aus Cash. Der erste Monat zählt nicht. Ein Fehlsignal ist hier ein solcher Wechsel mit nichtpositiver Satellitenrendite nach Kosten bis unmittelbar vor der nächsten Umschichtung. Der letzte Monat enthält die Liquidation. Die Einstufung erfolgt rückblickend und hat keinen Einfluss auf Orders.

Im jüngeren Fenster stimmen die Auswahlen in 69 von 83 Monaten überein. Anders als in der früheren reinen Rangdiagnose zählt hier die Cashentscheidung. Im einfachen Kostenfall bei zwei Tagen Abstand scheitern 13 von 40 stabilen Wechseln und 6 von 10 abweichenden. Bei drei Tagen Abstand sind es 12 von 39 und 4 von 9. Die abweichenden Gruppen sind klein. Ihr durchschnittliches Netto wechselt mit dem Signalabstand das Vorzeichen. Daraus folgt kein neuer Filter.

## 131–140 · Gemeinsame Risiken

[Rekonstruktion des Kerns](exposure.md) und [Risikobeiträge](risk.csv). Je Markt werden beide USD-Bestände addiert und durch den gemeinsamen Tageswert einschließlich Cash geteilt. Eine Überschneidung liegt vor, wenn beide Konten am selben Tagesende denselben Markt halten. Die Messung erfasst keine Überschneidungen einzelner Aktien innerhalb von QQQ und SPY.

Im jüngeren Basisfall mit erstem Ausführungstag, erster Kerneröffnung und zwei Tagen Signalabstand überlappen sich die Konten an 1.482 von 1.736 Tagen. Die größte Einzelposition ist GLD mit 55,04 % am 31.01.2020. Der Satellit erklärt 51,67 % der täglichen Portfoliovarianz. Vom maximalen Rückgang um 12,27 Prozentpunkte entfallen 9,16 auf den Satelliten und 3,12 auf den Kern. Rundungsdifferenzen sind möglich.

Die täglichen Renditebeiträge sind die Wertänderungen der Teilkonten geteilt durch den vorherigen Gesamtwert. Die Kovarianz eines Beitrags mit der Gesamtrendite geteilt durch deren Varianz ergibt den jeweiligen Anteil. Die Verlustbeiträge beziehen sich auf dasselbe Hoch und Tief des Gesamtportfolios. Sie können bei gegenläufiger Entwicklung negativ sein. Der 04.09.2020 entfällt auf dem gemeinsamen Raster wegen eines fehlenden Coinbase-Wertes. Untertägige und zwischenzeitliche Wochenendtiefs bleiben unbekannt.

## 141–150 · Gesamturteil

[48 Fälle](scores.csv), [Zusammenfassung](summary.csv) und [Krisen](crises.csv). Jede Zeile der folgenden Tabelle fasst 16 Fälle zusammen. Die Extremwerte können aus verschiedenen Fällen stammen.

| Ausführung | Niedrigste Jahresrendite | Größter Rückgang | Mindestens 12 % p.a. | Unter 15 % Rückgang | Alle Kriterien |
|---|---:|---:|---:|---:|---:|
| Tag 1 | 9,19 % | 13,91 % | 11/16 | 16/16 | 4/16 |
| Tag 2 | 7,52 % | 13,55 % | 6/16 | 16/16 | 0/16 |
| Staffel | 6,01 % | 15,75 % | 4/16 | 14/16 | 0/16 |

Alle Endergebnisse bleiben nach separatem Abzug der fünf besten positiven Monatsgewinne in USD positiv. Dabei werden Positionen nicht neu dimensioniert. Für die Vorabprüfung muss zusätzlich die untere Grenze des 95-%-Intervalls des durchschnittlichen monatlichen Nettovorteils gegen RE134 positiv sein. Jeweils 10.000 gepaarte Ziehungen mit Zurücklegen und Startwert 2151. Die ergänzende Blockprüfung zieht zusammenhängende Dreimonatsblöcke mit zyklischem Übergang und kürzt auf die ursprüngliche Länge. Bei ihr bleiben nur zwei der vier positiven Fälle übrig. Die Zeitfenster und Kostenvarianten sind keine unabhängigen Wiederholungen.

Im jüngeren Basisfall verliert die Staffel im ersten Quartal 2020 3,51 % gegenüber 1,70 % bei Tag 1. Im Jahr 2022 verliert sie 8,41 % gegenüber 7,74 %. Die jeweiligen Krisen beginnen mit dem letzten verfügbaren Gesamtwert vor dem Zeitraum bzw. mit dem Startkapital. Ein allgemeiner Schutz durch die Staffel ist nicht belegt.

## Reproduktion

Python 3.11 mit NumPy, pandas und PyArrow. DATA ist der absolute Pfad zum archivierten Ordner research/re131140 aus #2898 einschließlich Marktdaten und Vorgängermodulen. Im Modulordner ausführen. Die acht ursprünglichen Fälle aus M21.51–100 werden abgeglichen. Temporäre Bestands- und Depotdateien verbleiben außerhalb des Repositories.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```

[Claude #2981](https://github.com/Achi1984/meridian/actions/runs/52111975866) prüft die vier Zerlegungen der Zeitunterschiede. [Copilot #2983](https://github.com/Achi1984/meridian/pull/2983) berechnet die Varianzanteile für alle 48 Fälle mit Bruchrechnung. Ein zusätzlicher Prüflauf löst die Gebührenrechnung der Staffel direkt. Ein Regressionstest stellt sicher, dass bei unveränderter Position keine Orderkosten entstehen.
