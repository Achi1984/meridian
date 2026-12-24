# Meridian M13.76–80 · Was bringt das Bündeln kleiner Rückkäufe?

24.12.2026 · [Vorabplan #2390](https://github.com/Achi1984/meridian/issues/2390) · [Claude-Gegenrechnung #2391](https://github.com/Achi1984/meridian/issues/2391) · [Ausgangsmodell](../ok75/README.md)

**Keine Übernahme.** Die Bündelung verringert kleine Orders. Der finanzielle Zusatznutzen gegenüber der Umsatzregel hängt bei OKX von einem einzigen Kontrakt ab. Zusätzlich fehlen historische Mengenfilter. Ausschließlich historische D7-Shorts vom 01.12.2021 bis 30.11.2026 UTC, 2027 bleibt reserviert. Keine Änderung an laufenden Systemen.

## M13.76 · Historische Handelbarkeit

- [OKX](rules.csv) bietet 28 belegte Einführungspreisschritte bei 41 Kontrakten. Für keinen ist hier das vollständige Paar aus Mindestmenge und Mengenschritt zum Orderzeitpunkt belegt. Aus den [60 Minuten vor Einstieg](pre.csv) leiten wir Kontraktwerte ab. Im Szenario mit ganzen Kontrakten sinkt das kumulierte Einstiegsnominal bei 10 bp um 87,63 USDT. Das ist weniger Exposition. Allein dadurch fällt das Ergebnis der Sofortvariante von 129,41 auf 119,41 USDT. Die Kontrollausstiege bleiben hypothetisch, 6 sofortige, 94 gleich verteilte und 17 umsatzabhängige Käufe verletzen das angenommene Raster. Bei Bündelung sind es null.
- [Binance](bin_rules.md) liefert 118 Einführungsmeldungen und 14 explizite Mindestmengen. ALL ist ein Index, NAORIS bleibt ohne belastbares Raster. 160 von 160 prüfbaren gebündelten Käufen aus der ungerundeten Simulation verfehlen das beobachtete Raster. Die Null in der Spalte offgrid bei Binance bedeutet fehlende Rasterprüfung im Hauptmodell. Ein [separater Stresstest](bin_grid_stress.csv) mit beobachteten Schritten ergibt auf 130 Trades 144,03 gegenüber 143,89 USDT bei Sofortkauf. Die Beobachtungen ersetzen keine verbindlichen Filter.
- 5 USDT sind eine Szenariogrenze. Die [Quellen](bin_rules.md) erläutern insbesondere die Ausnahme für reine Positionsreduktionen. Vor einer Übernahme brauchen wir zeitgenaue Mengen- und Wertgrenzen nach Ordertyp sowie eine Kontrollvariante mit ebenfalls ausführbaren Teilmengen.

## M13.77 und M13.78 · Markttiefe und Verzögerung

Aus 82 OKX-Tagesarchiven sind 716 von 728 Zeitpunkten verwendbar. Letztes Buch strikt vor Zielzeit, höchstens 300 Sekunden alt, bis zu 20 Briefstufen. Bei fehlender Tiefe bleibt die Ausführung offen. AVAAI und POPCAT haben Lücken, nur AVAAI entfällt bei den hier verwendeten Ausstiegen. 50 von 51 gebündelten Käufen sind ohne Verzögerung abgedeckt, fünf brauchen mehr als eine Stufe, maximal drei. Nach fünf Sekunden sind es maximal acht. Die unabhängige Referenz prüft den volumengewichteten Preis. Auf Binance liegen für 153 von 161 Käufen nur Summen im 1-Prozent-Band vor.

[Netto in USDT](latency.csv) auf denselben 40 vollständigen OKX-Trades mit 10 bp Einstieg und 5 bp Ausstieg zusätzlich zum Buchpreis. Ein Stopp erhält keinen besseren Preis als im Basismodell. Die Zeitverschiebung betrifft nur das Buch, Signale und Funding bleiben fix. Historische Momentaufnahmen können keine Ausführung garantieren.

| Verzögerung | Sofort | Umsatzregel | Gebündelt | Mehrwert zur Umsatzregel |
|---|---:|---:|---:|---:|
| 0 ms | 124,97 | 125,54 | 125,59 | 0,048 |
| 250 ms | 125,09 | 125,52 | 125,57 | 0,050 |
| 1 s | 124,95 | 125,43 | 125,48 | 0,052 |
| 5 s | 124,33 | 124,73 | 124,79 | 0,055 |

[Nachträgliche Einflussanalyse](influence.csv), rein beschreibend. Gegenüber der Umsatzregel sind zwei Ergebnisse besser, vier schlechter und 34 unverändert. Ohne den größten positiven Beitrag RAVE liegt die Differenz je nach Verzögerung zwischen −0,045 und −0,041 USDT.

## M13.79 · Bündelung

Die Umsatzregel verteilt Rückkäufe auf die letzten fünf Minuten vor dem Zeitlimit von 120 Stunden. Kleine Mengen werden bis zum nächsten geplanten Kauf gesammelt. Wir vermeiden Restbeträge unter 5 USDT, soweit möglich. Stopp und Endtermin bleiben verbindlich. Im Standardlauf sinken die Käufe unter 5 USDT bei OKX von fünf auf null und bei Binance von 22 auf zwei (CATI 4,47 und FIGHT 4,62 USDT). Gleichzeitig steigen Käufe über 1 % des Vorminutenumsatzes von eins auf zwei bzw. von null auf fünf.

## M13.80 · Gesamtergebnis und Robustheit

[Summen in USDT](results.csv) je Börse, 1.000 USDT Startkapital, feste Einstiege je Kostenlauf ohne Reinvestition der Differenz. 41 OKX- und 131 Binance-Trades. Standard 10 bp pro Seite. Stress 20 bp pro Seite ohne die fünf besten positiven Einstiegswochen der jeweiligen Variante. OKX-Funding beruht weiter auf Ersatzpreisen. Die größere Stichprobe und andere Kosten erklären Abweichungen zur Buchrechnung.

| Variante | OKX | OKX Stress | Binance | Binance Stress |
|---|---:|---:|---:|---:|
| Sofort | 119,41 | 19,56 | 141,10 | 16,42 |
| Gleich verteilt | 119,12 | 19,52 | 141,01 | 16,39 |
| Umsatzregel | 119,93 | 20,52 | 141,05 | 16,50 |
| Gebündelt | 119,99 | 20,22 | 141,29 | 16,72 |

Vierwochenblöcke, 20.000 Bootstrap-Ziehungen der wöchentlichen Gesamtergebnisse. Die beiden neuen Tests bewerten das Gesamtergebnis der Bündelung, nicht deren Differenz zur Kontrolle. t beträgt 2,27 und 1,93. Nach Holm und Bonferroni über die [122 Versuche](family.csv) betragen beide korrigierten p-Werte jeweils 1,00. Kein belastbarer Nachweis.

## Reproduktion

Mit den historischen Eingaben der Vorgängerversionen im Ordner dieses Berichts ausführen. Die kompakten Buchauszüge liegen als quotes00 bis quotes14 bei. Die Sammler sind für die Reproduktion aus diesen Auszügen entbehrlich.

```sh
python sim80.py
python audit80.py
python depth80.py
python stress_grid.py
python attribution.py
python -m unittest discover
python -m unittest discover -s independent80
```
