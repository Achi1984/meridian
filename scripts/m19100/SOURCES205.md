# RE16–20 · Zwei öffentliche Trendregeln für BTC und ETH

**Kein Kandidat belegt eine von wenigen Gewinnwochen unabhängige Rendite.** Die Bitcoin-Momentumvariante erwirtschaftete ihr gesamtes Ergebnis in einer einzigen Position. Die beiden Ethereum-Varianten verloren Geld. Alle Berechnungen sind eigene historische Spot-Simulationen.

## RE16 und RE17 · Vorab festgelegte Regeln

- **SMA 50/200.** [Charles Schwab, How to Trade a Simple Moving Average](https://workplace.schwab.com/story/how-to-trade-simple-moving-averages) illustriert die Kreuzung zweier einfacher Durchschnitte über 50 und 200 Tage an Aktien. Für Meridian gilt täglich nach dem UTC-Schlusskurs eine Long-Position, wenn der kürzere Durchschnitt über dem längeren liegt. Andernfalls bleibt das Konto in USDT.
- **Zwölfmonatsmomentum.** [Moskowitz, Ooi und Pedersen, Time Series Momentum](https://www.aqr.com/Insights/Research/Journal-Article/Time-Series-Momentum) und die [Beschreibung der Originaldaten](https://www.aqr.com/insights/datasets/time-series-momentum-original-paper-data) untersuchen zwölfmonatige Überschussrenditen und monatliche Long- und Short-Positionen auf Terminmärkten. Die hier getestete Spot-Übertragung hält BTC bzw. ETH bei positivem Kursvergleich mit dem Schluss vor zwölf Kalendermonaten, sonst unverzinste USDT. Geprüft wird nach jedem Monatsultimo. Bei unverändertem Zustand bleibt die Position bestehen.

Diese Quellen beschreiben die Ausgangsideen. Die Märkte, Ausführungszeitpunkte, Gebühren und Spot-Annahmen sind eigene Festlegungen. Die Ergebnisse sind keine Replikation der Studien. Es wurde kein externes Strategieprogramm ausgeführt.

## RE18 · Ausführung und Nachrechnung

Der Datenbestand aus [Binance Spot](https://data.binance.vision/?prefix=data/spot/monthly/klines/) umfasst Dezember 2021 bis November 2026. panel205.py prüft die archivierten 15-Minuten-Dateien gegen die zugehörigen Prüfsummen. Der Kurs der letzten abgeschlossenen Vierstundenkerze eines UTC-Tages liefert den Schlusskurs. Die fehlenden Intervalle vom 24.03.2023 zwischen 12:45 und 13:45 UTC berühren die verwendeten Schluss- und Ausführungskurse nicht.

Simulationsbeginn ist der 01.01.2023. Jede Variante startet mit 1.000 USDT, investiert den jeweiligen Kontostand einschließlich Gebührenreserve ohne Hebel und zahlt pro Kauf und Verkauf 7 oder 14 Basispunkte. Bei einem Signalwechsel gilt der Eröffnungskurs um 00:15 UTC. Offene Positionen werden am 30.11.2026 um 23:45 UTC zum letzten verfügbaren Eröffnungskurs geschlossen. Der Haltevergleich nutzt dieselben ersten und letzten Ausführungszeitpunkte. Mengen sind anteilig. Reale Mindestlose, Markttiefe, zusätzliche Slippage und Ausfälle sind nicht modelliert.

Eine zweite Rechnung über die 23:45-UTC-Schlusskurse der ursprünglichen 15-Minuten-Kerzen und die Verkettung der Preisverhältnisse nach Kosten bestätigte alle zwölf Nettoergebnisse auf 0,000001 USDT genau.

## RE19 · Ergebnis und Risiko

Beträge in USDT. Der Drawdown misst den größten prozentualen Rückgang vom bisherigen Höchststand. Die letzten beiden Spalten beziehen sich auf 14 Basispunkte pro Seite.

| Markt | Regel | Verkäufe | Netto 7 bp | Netto 14 bp | Drawdown realisiert | Drawdown Tageswerte |
|---|---|---:|---:|---:|---:|---:|
| BTC | SMA 50/200 | 5 | 427,43 | 417,47 | 36,35 % | 52,98 % |
| BTC | Zwölfmonatsmomentum | 1 | 1.916,33 | 1.912,25 | 0,00 % | 32,02 % |
| BTC | Halten | 1 | 2.612,70 | 2.607,65 | 0,00 % | 52,97 % |
| ETH | SMA 50/200 | 5 | −317,71 | −322,47 | 52,58 % | 69,77 % |
| ETH | Zwölfmonatsmomentum | 3 | −118,20 | −121,90 | 23,93 % | 58,38 % |
| ETH | Halten | 1 | 394,25 | 392,30 | 0,00 % | 67,55 % |

Die einzige Bitcoin-Momentumposition lief vom 01.07.2023 bis 01.12.2025 über 884 Tage. Ein realisierter Drawdown von null sagt bei einem einzigen gewinnbringenden Verkauf wenig aus. Die täglichen Bewertungen zum Schlusskurs zeigen einen vorübergehenden Rückgang um 32,02 %. Auch Tageswerte erfassen keine untertägigen Tiefpunkte.

## RE20 · Konzentration

Jede Reihe hat höchstens fünf aktive Verkaufswochen. Der Ausschluss der fünf besten realisierten ISO-Wochen hinterlässt daher **keine auswertbaren Restwochen**. In [external205.csv](external205.csv) bleibt closed_ex5 leer.

Als zusätzliche Diagnose summiert marked_ex5 die täglichen Wertänderungen inklusive offener Positionen nach UTC-ISO-Wochen und entfernt die fünf größten Wochensummen. Bei 14 Basispunkten verbleiben für BTC-Momentum +140,52 USDT. Alle übrigen Reihen sind negativ. Es findet keine erneute Positionsberechnung statt. Deshalb können rechnerische Abzüge auch größer als das Startkapital sein. Die Zusatzdiagnose ersetzt keinen Test mit weiteren unabhängigen Trades.

## Reproduktion

Mit lokalem, geprüftem Archiv und den Meridian-Modulen history.py und panel205.py ausführen. Die Jahressperre Wien bleibt aktiv.

    python external205.py /tmp
    python -m unittest test_external205
