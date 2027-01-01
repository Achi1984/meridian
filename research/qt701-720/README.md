# QT701–720 · Wie viel des Kelly-Effekts bleibt bei gleicher Schwankung?

Stand 1. Januar 2027, Vorabfestlegung #3864. Auf #3856 mit #3875. Reine Analyse. ALGO Long und XRP Short bleiben unverändert. Kein Eingriff in Trading, iOS oder Betrieb. Der Vorwärtszeitraum 2. Januar bis 31. März 2027 hat noch nicht begonnen.

## Ergebnis für die Entscheidung

Bei gleicher realisierter Streuung ist der Gewinnunterschied klein. Die vorliegenden Daten rechtfertigen weder eine Bevorzugung von Kelly noch einen neuen BTC-Filter. Die offene Position macht beim Rückgang wesentlich mehr aus als der Unterschied zwischen den Größenregeln.

| Januar–November 2022–25, ab Gruppe 31 | Netto USDT | Standardabweichung je Gruppe | Rückgang nach Abschluss | Rückgang mit Minutenextremen |
|---|---:|---:|---:|---:|
| Viertel-Kelly | 55,28 | 3,03 | 0,52 % | 1,03 % |
| Festes Viertel | 81,97 | 4,32 | 0,82 % | 1,49 % |
| Feste Größe mit gleicher Streuung | 57,53 | 3,03 | 0,58 % | 1,05 % |

## QT701–705 · Jahres- und Phasenprüfung

phases.csv summiert die ursprünglichen Trades mit je 1.000 USDT Sollnominal, unabhängig von der Portfoliogröße. Primär 89 Ausführungen 2022–25. 24 weitere aus 2026 waren Grundlage der Auswahl. ALGO erzielt mit BTC-Richtung +466,07 bei 32 Ausführungen, gegen die Richtung −10,95 bei einer. XRP erzielt +179,58 bei 51 bzw. +74,78 bei fünf. Zusätzliche Bedingung ist nur das Vorzeichen der BTC-20-Tage-Rendite. Beide Strategien haben schon einen BTC-Filter. Keine kausale Aussage über dessen Mehrwert.

ex3 verdoppelt die Ausführungskosten und entfernt die drei besten positiven UTC-Einstiegstage pro Teilstichprobe. XRP fällt von +34,01 auf −101,60 ohne 2025, ALGO von +100,48 auf −21,07 ohne 2024. Auch die früheren Gewinne sind daher von einzelnen Jahren abhängig. Gebühren, Funding und Ausführungen wie QT700.

## QT706–710 · Vergleich bei gleicher Streuung

results.csv nutzt die unveränderten Gruppen von QT700 mit 1.000 USDT Start. Die ersten 30 abgeschlossenen Gruppen bilden die Mindesthistorie. In diesem Datensatz gibt es je Gruppe eine ausgeführte Position. Keine Beobachtung gleichzeitiger Verluste beider Märkte. Für history bleiben 59 und für combined einschließlich 2026 83 Gruppen. Kelly und matched (festes Viertel) reproduzieren ihre jeweiligen Kontostände aus QT700 mit einer Toleranz von 0,0000001 USDT. Das ungenutzte Budget der jeweils anderen Strategie bleibt frei.

equal_sd multipliziert die Beträge der ursprünglichen Ausführungen mit dem konstanten Quotienten aus Standardabweichung der Kelly-Gruppenergebnisse und derjenigen der ursprünglichen Trades. Bei Teilfüllungen gilt dieselbe Quote. Das geschieht für jede Stichprobe und Kostenstufe separat, ausschließlich rückblickend. Gleiche Streuung bedeutet weder gleiches Extremrisiko noch eine handelbare Kalibrierung. Bei doppelten Kosten bleiben +50,40 für Kelly und +52,26 bei gleicher Streuung. Kein Signifikanznachweis.

## QT711–715 · Rückgänge während offener Positionen

33 geprüfte Binance USD-M Markpreisarchive. risk.csv enthält die ungünstigsten und günstigsten Beträge pro ursprünglicher Position einschließlich Endabrechnung. Je Minute wird die günstige vor der ungünstigen Bewegung angesetzt, einschließlich ganzer Einstiegs- und Ausstiegsminute. Diese Reihenfolge belastet den Drawdown und kann ihn überschätzen. Positionen an gemeinsamen Minutengrenzen werden nacheinander abgerechnet. Einstiegsgebühr ab Beginn, Funding zum erfassten Zeitpunkt, tatsächliches simuliertes Netto bei Abschluss. Preise sind keine ausführbaren Quotes. Alle verfügbaren QT680-Marginwerte erneut geprüft.

## QT716–720 · Hebel und Reproduktion

collateral.csv hält das Nominal konstant. all enthält auch die ersten 30 Gruppen, sized nur die danach. Schwelle wie QT680 mit isolierter Margin von 1/Hebel und angenommenen 0,5 % Mindestmargin auf den Markwert. Engster Puffer bei 10× am 12. Mai 2022 vor Beginn der Gewichtung mit 12,22 USDT pro 1.000. Danach 25,78 am 5. August 2024. Keine Schwellenverletzung. Staffelung, Liquidationsgebühren, Gaps jenseits der Daten und Cross-Margin fehlen.

results.csv simuliert zusätzlich 3×, 5× und 10× durch lineare Skalierung der ursprünglichen 1×-Positionsbeträge bei gleichem Marginbudget. Kein erneutes Sizing auf gehebeltes Vermögen, keine erneute Prüfung größerer Füllmengen. Der Kelly-Rückgang anhand der Minutenextreme steigt in history von 1,03 % auf 2,91 %, 4,59 % und 8,11 %. Das sind Stressszenarien, keine Hebelempfehlung.

Python 3.12, pandas 2.2.3, numpy 2.3.5 und curl. Im Repository-Stamm dieses PR starten.

    git fetch origin pull/3875/head
    tmp=$(mktemp -d)
    git archive 23f14fad27ceb3c3acc1efed2b55a62802cc47ba research/btc171-180 research/btc291-300 | tar -x -C "$tmp"
    cp -R research/qt701-720 research/qt681-700 research/qt661-680 research/qt641-660 "$tmp/research/"
    cd "$tmp/research/qt701-720"
    python path720.py
    python -W error -m unittest

Alle 96 Rückgänge mit Claude-Lauf 53204968147 bis 1e-10 als Bruchteil verglichen. Optional dd_ref.py in PYTHONPATH legen und ausführen.

    python -c "from path720 import run; from dd_ref import maxdd; run(maxdd)"
