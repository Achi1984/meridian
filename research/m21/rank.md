# M21.01–10 · Historische Ranglisten

[75 historische Vergleichsvarianten](historical.csv) aus zwei getrennten Versuchsreihen. Die Reihen haben unterschiedliche Zeiträume, Bewertungszeitpunkte, Währungen und Handelskosten. Innerhalb jeder Reihe entscheidet der jeweils schwächste Fall. Bei Gleichstand gilt die alphabetische Modellbezeichnung. Eine Rangposition allein rechtfertigt keine Freigabe. Die Ranglisten erfassen die vergleichbaren Archive, keine privaten Kontostände oder zusätzlichen externen Dienste.

## RE · 51 Modelle mit je acht Fällen

| Rang | Modell | Niedrigster Calmar | Niedrigste Jahresrendite | Größter Rückgang |
|---|---|---:|---:|---:|
| 1 | RE141 | 0,915 | 8,01 % | 10,11 % |
| 2 | RE134 | 0,896 | 7,87 % | 10,13 % |
| 3 | RE146 | 0,848 | 8,25 % | 11,48 % |

Der Calmar ist im jeweiligen Versuch die jährliche geometrische Rendite geteilt durch den maximalen Rückgang. Die Extremwerte verschiedener Spalten können aus verschiedenen Versuchen stammen. Das Archiv RE141–150 verwendet 1.000 USD, 2015–19 und 2020 bis November 2026, jeweils zwei Kostenstufen und zwei Ausführungstermine. RE141 unterstellt die volle modellierte Verzinsung der ETF-Reserve. Diese Kondition ist nicht als Brokerangebot belegt. RE134 bleibt die defensive Kontrolle. Kein Modell erfüllt die dortigen Ziele von mindestens 12 % jährlich, unter 15 % Rückgang und positivem Gewinn ohne die fünf besten positiven Wochen in allen acht Fällen.

## M20 · 24 Varianten mit je vier Fällen

| Rang | Variante | Niedrigstes Netto in USDT | Größter Rückgang | Schlechtestes Netto ohne fünf beste Wochen in USDT |
|---|---|---:|---:|---:|
| 1 | defensiv mit kurzfristigem Veto | 99,15 | 9,44 % | −105,87 |
| 2 | ALGO in beiden Teilkonten | 75,27 | 12,69 % | −167,09 |
| 3 | defensiv mit Cash unter BTC-SMA200 | 75,26 | 10,24 % | −137,86 |

1.000 USDT je Paar. Die Zeiträume reichen vom 29.01.2022 bis 31.12.2023 sowie vom 29.01.2024 bis 30.11.2026 UTC. Je Seite 7 bzw. 14 Basispunkte einschließlich gesonderter Fundingabrechnung im Netto. Der Rückgang erfasst offene Positionen auf dem 15-Minuten-Raster. Früh fehlen je Variante ein bis zwei Bewertungszeitpunkte. Die Spalten early und late enthalten das Netto je Fenster und Kostenstufe. Über alle 24 Varianten ist der schwächste Wochenstress negativ. Für den ersten Platz fällt das jüngere Netto bei 14 Basispunkten mit 663,74 USDT erheblich unter die 975,10 USDT der Referenz fixed.

Quellen sind die M20-Vergleiche mit vollständigen gemeinsamen Kennzahlen aus [41–60](../m20next/results.csv), [61–80](../m2061/comparison.csv), [81–100](../m2081/gates.csv), [101–120](../m20101/scenarios.csv), [121–135](../m20121/outcomes.csv), [136–140](../m20121/short136.csv), [141–160](../m20141/scores.csv), [171–175](../m20161/capital171.csv) und [196–200](../m20181/final196.csv). Übernommene Referenzen werden einmal gezählt und auf Übereinstimmung geprüft. Der Name cash bezeichnet das getrennte Paar aus M20.61. Die Cash-Kontrolle aus M20.81 mit vollständig pausierter Rotation heißt hier single_algo_cash. Isolierte 500-USDT-Teilkonten, Einzeltrade-Summen und Maker-Szenarien sind ausgeschlossen.

## Nachrechnung

Die Datenbasis endet am 30.11.2026. rank.py prüft die SHA-256-Summen der Eingaben vor der Auswertung. Im Modulordner mit Python 3.11 und der Originaldatei aus research/re141150 ausführen.

```sh
python -m unittest test_rank
python rank.py "$RE_COMBINED" | diff -u historical.csv -
```
