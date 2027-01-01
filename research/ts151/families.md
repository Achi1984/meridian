# TS11–35 · Fünf vorab festgelegte Signalmodelle

Jede Zeile beschreibt **eine** Forschungsidee mit fünf Arbeitsschritten. Keine Optimierung, keine historische Auswertung, keine Orders. Die Regeln sind Meridian-Hypothesen. Die Parameter stammen aus keiner Renditesuche.

| Familie | Daten | Merkmal | Entscheidung | Zielgewicht | Kontrolle |
|---|---|---|---|---|---|
| TS11 | 11 BTC und ETH, 61 Kurse | 12 Logpreisverhältnis ETH/BTC | 13 Letzter Wert mindestens zwei Stichprobenstandardabweichungen vom Mittel der 60 Vortage entfernt | 14 Teure Seite −50 %, günstige +50 % | 15 Gleichlauf und ETH-Sprung |
| TS16 | 16 BTC, 21 Kurse | 17 Logpreis | 18 Gleiche Schwelle gegen 20 Vortage | 19 Unterhalb +100 %, oberhalb −100 % | 20 Beide Richtungen und Cash |
| TS21 | 21 SPY, QQQ, GLD, 127 Handelstage | 22 Gesamtrendite über 126 Intervalle | 23 Eindeutig höchster positiver Wert | 24 Gewinner +100 % | 25 Cash und Zukunftsdaten |
| TS26 | 26 Sieben abgeschlossene BTC-Funding-Tage | 27 Summe der täglichen Dezimalraten | 28 Positiv, Long zahlt | 29 Spot +50 %, linearer Perp −50 % | 30 Vorzeichen und Null |
| TS31 | 31 Mindestens zehn liquide Perps, 29 Kurse | 32 Rangsumme aus 28-Tage-Momentum und niedriger Volatilität der täglichen Logrenditen | 33 Zwei stärkste long, zwei schwächste short | 34 Je 25 % des Kapitals, proportional reduzieren bei annualisierter Portfoliovolatilität über 10 % (365 Tage) | 35 Risikoskalierung und Spaltenreihenfolge |

`families.signal("TS11", observations, asof)` liefert vorzeichenbehaftete Kapitalanteile. Datenrahmen gemäß `_SPEC`, eindeutige UTC-Tagesmarken um Mitternacht, letzte verfügbare Marke gleich `asof`. Alle Daten müssen zum Entscheidungstermin nach dem Tagesabschluss bekannt sein. Bei TS21 den abgeschlossenen US-Handelstag mit seinem Sitzungstag kennzeichnen und erst nach Veröffentlichung auswerten. Bei TS26 alle real abgerechneten Funding-Ereignisse pro abgeschlossenen Tag aggregieren. Fehlende Tageswerte nie auffüllen. Bei TS31 nur das damals handelbare Universum übergeben. Keine nachträgliche Auswahl heutiger Überlebender.

Ohne Signal, bei konstanter Referenzreihe für die Umkehrmodelle oder Gleichstand an einer Auswahlgrenze bleibt das Kapital in Cash. Die Paarstrategie neutralisiert den Dollarbetrag. Kointegration, Beta-Neutralität und positive Nettoerträge sind ungeprüft. Historisches Funding ist ein Signal und keine zugesicherte Zahlung.

Vor jeder historischen Auswertung gelten das Wochenlimit, ein eigener datierter Prüfplan mit Benchmark, Ausführungszeitpunkt, Haltedauer und Kosten sowie die unabhängige Prüfung der Daten. Insbesondere fehlen im Signalmodul die Prüfung gegen den Börsenkalender, Liquiditätsnachweis, Delistings, Funding-Vollständigkeit, Ausführung, Margin und Abrechnung. Die Prüfung in `_window` erfasst technische Lücken und ersetzt diese Nachweise nicht. Kein Modell ist freigegeben.

Synthetische Prüfung im Modulverzeichnis mit `python -m unittest -v test_families`.
