# M19.131–135 · Verkauf, Open Interest und Marktbreite

**Ergebnis vom 26.12.2026** Keinen Zusatzfilter übernehmen. Die Kombination aus Erholungs-Long und unabhängigem Short erreicht 2026 bei doppelten Kosten +126,61 USDT. Nach Ausschluss der fünf besten Wochen bleiben +15,71 USDT. Über die längere Historie sind es +36,52 bzw. −135,85 USDT. Alle drei Zusatzfilter schwächen das 2026-Ergebnis dieses Portfolios.

[Vorabplan](https://github.com/Achi1984/meridian/issues/2701) · [100 Kontoläufe](scores135.csv) · [30 Erholungs-Longs](trades135.csv) · [Gewinner und Verlierer](diagnosis135.csv) · [OI-Datenqualität](OI135.md)

## M19.131–133 · Merkmale vor dem Einstieg

Die Merkmale werden am ALGO-Signalzeitpunkt t bestimmt. Die ersten beiden Stundenfenster sind die abgeschlossenen Stunden vor t, jeweils vier Binance-Perpetual-Kerzen. Käufe bezeichnen das von aggressiven Käufern ausgeführte Volumen in ALGO. Die verbleibende Menge wird aggressiven Verkäufern zugerechnet. M19.123 setzt eine negative mittlere 24-Stunden-Rendite von BTC und ETH bis t−1h und zuletzt eine positive Stunde beider Märkte voraus.

| Zusatzbedingung zu M19.123 | Gewinner in Bärenphasen | Verlierer in Bärenphasen |
|---|---:|---:|
| M19.131 · zuerst mehr als die Hälfte Verkäufe, dann geringere Verkaufsmenge bei steigendem Kaufanteil | 2 von 7 | 0 von 3 |
| M19.132 · ALGO steigt in der letzten Stunde und OI sinkt von t−65 bis t−5 Minuten | 6 von 7 | 1 von 3 |
| M19.133 · mehr steigende Märkte als in der Vorstunde und mindestens drei von ADA, DOGE, ETH, SOL und XRP positiv | 4 von 7 | 3 von 3 |

M19.132 ist das auffälligste Merkmal. Die zehn Trades liegen in nur sechs Bärenphasen. Sechs der sieben Gewinner stammen aus 2026 und alle drei Verlierer aus der früheren Periode. Die zeitliche Häufung erschwert die Interpretation. Nur drei der 83 ALGO-Signale haben ein verfügbares Archiv für Kaufliquidationen vor dem Signal. Bei den 30 ausgeführten Erholungs-Longs ist es nur ein Fenster. OI-Abbau allein belegt keine erzwungene Schließung von Shorts.

## M19.134 · Wie lange hielt die Erholung?

Beide Vergleichsmärkte werden mit ihrem jeweiligen Kurs am Signalzeitpunkt verglichen. Getrennte Endpunkte, keine Aussage über den dazwischenliegenden Verlauf.

| Beide höher nach | 7 Gewinner im Bärenmarkt | 3 Verlierer im Bärenmarkt |
|---|---:|---:|
| 1 Stunde | 3 | 0 |
| 4 Stunden | 7 | 0 |
| 24 Stunden | 5 | 0 |

Diese Werte wurden erst nach der Kontosimulation angefügt. Die Vierstundenbeobachtung fällt bereits mit dem ersten planmäßigen Ausstieg zusammen. Sie ist kein zulässiges Einstiegsmerkmal.

[Nachträgliche Ausstiegsdiagnose](https://github.com/Achi1984/meridian/issues/2704) · [Paarweise Ergebnisse](follow135.csv)

Von 30 Trades verlängerte Adaptive acht. Bei sieben davon standen beide Märkte höher. Die Verlängerung dieser sieben brachte insgesamt +40,65 USDT gegenüber dem regulären Vierstundenverkauf mit gleicher Menge, Gebühren, Funding und Ausführungstakt. Nur drei der sieben Einzelbeiträge waren positiv. Der größte Beitrag lag bei +30,27 USDT am 28.02.2026. Nur am 02.04.2026 wurde ohne Bestätigung beider Märkte verlängert, mit −23,82 USDT Differenz. Ein einzelner Gegenfall erlaubt keinen belastbaren Filtertest. Spätere Kontobelegungen wurden in dieser Diagnose nicht verändert.

## M19.135 · 50 % Erholungs-Long und 50 % unabhängiger Short

1.000 USDT Gesamtkapital, 14 Basispunkte je Seite inklusive modellierter Slippage, Funding zusätzlich. Die Short-Regel M19.124 handelt den stärksten Vortagesgewinner nach mindestens 5 % Anstieg und nicht positiver Schlussphase über vier Stunden. Nur die Long-Seite erhält den jeweiligen Zusatzfilter. Der Drawdown basiert auf geschlossenen Positionen. Offene Verluste können höher liegen.

| Long-Seite | 2026 netto | 2026 ohne Top 5 | 2026 Drawdown | 2024–26 netto | 2024–26 ohne Top 5 |
|---|---:|---:|---:|---:|---:|
| M19.123 | +126,61 | +15,71 | 1,79 % | +36,52 | −135,85 |
| + Verkaufserschöpfung | +94,33 | −3,19 | 1,80 % | +17,36 | −116,95 |
| + OI-Abbau | +118,15 | +6,51 | 1,79 % | +24,06 | −140,93 |
| + Marktbreite | +81,57 | −2,46 | 1,87 % | −50,48 | −181,24 |

Bei 7 Basispunkten je Seite liefert der ungefilterte Mix 2026 +145,53 USDT und +29,00 ohne die fünf besten Wochen. Der reine Long mit OI-Bedingung liefert 2026 bei 14 Basispunkten +109,75 USDT aus fünf Trades in fünf Wochen. Ein Rest ohne fünf Wochen ist daher nicht messbar. Im Mehrjahresfenster sinkt der reine Long mit OI-Filter auf +103,56 USDT mit 13,05 % realisiertem Drawdown.

Die stärkste zusammenhängende Marktphase wird je Konto über die Summe der Geschäfte nach Einstiegstag ermittelt. Entfernt man diese Phase nachträglich, bleiben beim Portfolio ohne Zusatzfilter 2026 +90,72 USDT und über den Gesamtzeitraum −46,07 USDT. Für Top-5-Wochen zählt die UTC-Verkaufswoche. In beiden Fällen bleiben andere Positionen unverändert.

## Reproduktion und Grenzen

Vom 29.01.2024 bis einschließlich 20.12.2026 UTC, Teilperioden mit Neustart. Zwei Kostenstufen und Kontoführung aus M19.130. Die Zeiträume waren bereits Gegenstand früherer Studien. Keine 2027-Daten. Keine Änderungen an den Paperbots.

In scores135.csv steht long für M19.123 und mix für M19.123 mit M19.124. Die Basis zum Vergleich der Long-Filter ist long, bei Mischungen mix. M19.125 bezeichnet das frühere 50/50-Konto mit ungefiltertem Adaptive. cash hält die Hälfte des Kapitals für M19.123 vor und lässt den Rest unverzinst. Leere Felder sind unbekannt. passes bewertet nur die jeweilige Zeile. Die Übernahme verlangt bei 7 und 14 Basispunkten für 2024–25, 2026 und das gesamte Fenster positive Reste nach Ausschluss eigener und Basis-Spitzenwochen, besseren eigenen Rest, keinen höheren Drawdown sowie mindestens 90 % eines positiven Basisnettos bzw. positives Netto bei schwacher Basis.

Lokale Archive wie M19.130 mit m194ctx. Die [Claude-Referenz](https://github.com/Achi1984/meridian/actions/runs/52011873376) prüft 83 historische und 10.000 synthetische Eingaben. Die separate Codex-Kontrolle überprüft die Auswahl von M19.131 und M19.133 und die Wochensummen bei 14 Basispunkten 2026 mit demselben Ausführungsmodell.

    python research135.py /tmp
    python diagnosis135.py
    python follow135.py /tmp
    python independent135.py /tmp
    python -m unittest test_features135 test_oi135 test_research135 independent135
    PYTHONPATH=/path/research/m19135_claude python cross135.py
