# M19.176–180 · Warum die Ausbrüche 2026 schwächer waren

**Entscheidung vom 26.12.2026** Die dynamische Gewichtung verbessert im Gesamtlauf das 50/50-Konto um 9,40 USDT und senkt den realisierten Drawdown um 0,95 Prozentpunkte. Ohne die fünf besten Wochen bleiben 22,62 USDT weniger als bei 50/50. Im Jahr 2026 erreicht sie nur 14,72 USDT gegenüber 127,40 USDT bei ALGO. Keine neue Regel erfüllt die Übernahmekriterien. M19.153 bleibt Referenz.

[Vorabplan](https://github.com/Achi1984/meridian/issues/2747) · [180 Kontoläufe](scores180.csv) · [Prüfmatrix](gates180.csv)

## M19.176 · Marktphase und Einzelbeiträge

Der bisherige Ausbruchs-Long handelt nach einem Tagesschluss über dem höchsten Hoch der vorangegangenen 20 Tage. Bei mehreren Signalen aus ADA, DOGE, ETH, SOL und XRP erhält der größte relative Schlussausbruch den Platz. 00:15 UTC Einstieg, 24 Stunden Haltedauer. Ergebnisse der getrennten Jahresläufe bei 1.000 USDT Startkapital, 14 Basispunkten je Seite einschließlich modellierter Slippage, dazu Funding. Zuordnung nach der M19.127-Phase beim Einstieg. Kein Einstieg lag in einer Bärenphase.

| Jahr | Bulle, Trades | Bulle, netto | Seitwärts, Trades | Seitwärts, netto | Gesamt netto |
|---|---:|---:|---:|---:|---:|
| 2024 ab 29.01. | 43 | +1.277,52 | 32 | −19,89 | +1.257,63 |
| 2025 | 18 | +187,30 | 23 | −77,87 | +109,43 |
| 2026 bis 20.12. | 5 | +87,86 | 28 | −196,30 | −108,44 |

Auf gleich große Einstiege normiert sank das mittlere Nettoergebnis pro Trade von +1,68 % auf −0,30 %. Von der Differenz von −1,98 Prozentpunkten entfallen rechnerisch −1,20 auf die geänderten Anteile der Marktphasen und −0,78 auf geringere Renditen innerhalb der Phasen. Diese nachträgliche Zerlegung multipliziert je Phase die Anteilsänderung mit der mittleren Rendite beider Jahre und die Renditeänderung mit dem mittleren Anteil. Sie beschreibt die Stichprobe und belegt keine Ursache.

2026 entfielen −16,78 USDT auf die Kursbewegung, −86,27 auf die modellierte Ausführung und −5,39 auf Funding. Ohne den größten Gewinner wären die fünf Bullenphasen-Trades zusammen bei −26,04 USDT gelandet. 2024 steuerte DOGE allein +660,87 USDT bei. Die Beobachtungen liefern keine Grundlage zur nachträglichen Auswahl einzelner Coins oder Phasen.

[Alle 149 Positionen mit Jahresreset](trades180.csv) · [Jahre, Märkte, Marktphasen und Ausreißer](breakdown180.csv) · [Zerlegung](contrast180.csv)

## M19.177 · Marktbreite und Volumen

Beide Signale verwenden ausschließlich abgeschlossene UTC-Tage. B gilt, wenn mindestens drei der fünf Vergleichsmärkte über sieben Tage gestiegen sind. V gilt, wenn der Mittelwert der fünf Volumenquotienten über eins liegt. Pro Markt wird das Volumen des letzten Tages durch den Median der 20 vorherigen Tage geteilt. Verglichen werden die eigenen OKX-Kontraktvolumina je Symbol. Eine konstante Umrechnung in Basismengen kürzt sich heraus. Eine Abweichung im verfügbaren ETH-Roharchiv bei Zeitstempel 1736402400000 änderte bei Gegenrechnung keine der 21 betroffenen Entscheidungen. Der Rohvergleich deckte nur einen Teil der Historie ab.

| Long-Auswahl | Trades | Netto 2024–26 | Ohne beste fünf Wochen | Netto 2026 |
|---|---:|---:|---:|---:|
| Ohne Zusatzfilter | 149 | +1.300,90 | −218,09 | −108,44 |
| B | 135 | +1.232,94 | −250,43 | −179,69 |
| V | 119 | +1.142,39 | −239,13 | −60,46 |
| B und V | 112 | +985,88 | −379,84 | −123,59 |

Alle vier Varianten sind im Gesamtlauf nach Ausschluss der fünf besten Wochen negativ. Die [Signaltabelle](signals180.csv) enthält die vor Einstieg berechneten Merkmale und getrennt davon die spätere Nettorendite als Bruchteil des eingesetzten Betrags.

## M19.178–180 · Gewichtung, Seitwärtsregel und Risikobudget

Für M19.178 erhält ALGO bei keinem, einem oder zwei positiven Kriterien 100 %, 75 % oder 50 % Zielgewicht. Das restliche Zielgewicht steht für den Long zur Verfügung. Die Gewichtung gilt jeweils für neue Positionen. Bereits gehaltene Positionen bleiben unverändert, freie Mittel begrenzen neue Käufe. Der Tagesverlauf kann daher von den Zielgewichten abweichen.

M19.179 kauft nur in Seitwärtsphasen. Der letzte Tagesschluss muss mehr als zwei Populationsstandardabweichungen unter dem Mittel der vorherigen 20 Schlüsse liegen. Die stärkste standardisierte Abweichung erhält den Platz. Bei gleicher Abweichung entscheidet die alphabetische Reihenfolge. Einstieg und Haltedauer entsprechen dem Ausbruchs-Long. Die 109 Trades erzielten +187,55 USDT bei 23,73 % Drawdown. Ohne die fünf besten Wochen blieben −251,84 USDT.

| Portfolio | Netto 2024–26 | Drawdown | Ohne Top 5 | Netto 2026 |
|---|---:|---:|---:|---:|
| ALGO M19.153 | 767,67 | 8,49 % | 118,44 | 127,40 |
| ALGO / Long 50/50 | 1.037,16 | 13,45 % | 298,92 | 12,13 |
| Dynamisch | 1.046,57 | 12,50 % | 276,30 | 14,72 |
| ALGO / Long / Seitwärts 50/25/25 | 760,81 | 8,95 % | 300,64 | 25,03 |
| Dynamisch mit Risikobudget | 389,56 | 6,35 % | 69,39 | −28,95 |
| 50/25/25 mit Risikobudget | 273,74 | 6,08 % | 91,64 | −11,19 |

M19.180 begrenzt bei Einstieg die Summe aus Nominalbetrag mal geschätzter Tagesvolatilität auf 2 % des verfügbaren Kontowerts bis 1.000 USDT. Maßstab ist die Populationsstandardabweichung der letzten 20 täglichen logarithmischen Renditen. Pro Komponente gilt ihr Gewicht am Budget. Die Schätzung offener Positionen bleibt bis zum Verkauf auf dem Einstiegswert. Das Verfahren begrenzt die modellierte Schwankung bei neuen Käufen. Tatsächliche Verluste können größer sein. Die geringeren Drawdowns gehen mit geringerem Kapitaleinsatz einher.

## Auswertung und Reproduktion

Der Drawdown beruht auf realisierten Verkäufen. Offene Verluste können höher liegen. Die jeweils besten fünf ISO-Wochen nach UTC-Verkaufszeit werden rechnerisch entfernt. Die Positionen werden dabei nicht neu simuliert. Konten starten pro Periode separat und enthalten nur vollständig abgeschlossene Trades. Gegen die unveränderten Kontrollen M19.153 und 50/50 müssen bei 7 und 14 Basispunkten Gesamtzeitraum, 2024–25 und 2026 jeweils bestehen. Gefordert sind positives Netto von mindestens 90 % der Kontrolle, kein höherer Drawdown, positiver Rest ohne eigene und ohne Kontroll-Top-5 sowie besserer eigener Rest. Die zusätzlichen Spalten pass_ref und pass_equal verwenden die gleiche Risikovariante. Bei den Einzeltests der Filter ist die erste Vergleichsgröße der ungefilterte Long.

Alle 30 ursprünglichen Kontrollläufe stimmen mit M19.175 überein. Die [Claude-Gegenprobe](https://github.com/Achi1984/meridian/issues/2748) bestätigte die Entscheidungslogik an 1.057 UTC-Tagen auf denselben Eingaben. Das ist eine historische Simulation ohne Beleg tatsächlicher Fills. 2027 ist gesperrt. Keine Änderungen an laufenden Konten.

Aus scripts/m19100 mit den eingefrorenen Archiven unter /tmp ausführen. Für die optionale Gegenprobe ref180.py auf PYTHONPATH legen.

```sh
python study180.py /tmp
python contrast180.py
python -m unittest test_*13[05].py test_*14[05].py test_*15[05].py test_*16[05].py test_*17[05].py test_*180.py
python cross180.py /tmp
```
