# M19.128 · Erholungsfilter auf fünf weiteren Märkten

**Keine Übernahme.** In keinem der 60 Vergleiche erfüllt M19.123 die Kriterien von M19.125. Der Filter senkt den realisierten Drawdown des Korbs. Bei 7 Basispunkten je Seite verschlechtert sich jedoch das Gesamtnetto von −10,40 auf −21,01 USDT.

[Alle 120 Kontoläufe einschließlich Kontrollen](transfer130.csv) · 29.01.2024 bis einschließlich 20.12.2026 UTC, 14 Basispunkte je Seite, Funding eingerechnet. Je Zeile starten beide Konten mit jeweils 1.000 USDT. Die letzten beiden Spalten zeigen das gefilterte Netto nach Entfernung der fünf besten UTC-Verkaufswochen der jeweiligen Variante bzw. der ungefilterten Basis.

| Markt | Basis netto | Filter netto | Filtertrades | Ohne eigene Top 5 | Ohne Basis-Top 5 |
|---|---:|---:|---:|---:|---:|
| ADA | −340,57 | −167,76 | 35 | −328,57 | −272,41 |
| DOGE | +114,64 | +33,78 | 22 | −184,29 | −87,61 |
| ETH | +24,17 | +59,23 | 7 | −6,79 | −14,23 |
| SOL | +152,08 | −49,68 | 11 | −115,18 | −108,95 |
| XRP | −273,78 | −111,04 | 23 | −215,43 | −199,93 |
| Gleichgewichteter Korb | −79,26 | −47,71 | 98 | −114,03 | −103,63 |

Der Korb nutzt maximal ein Fünftel des verfügbaren Budgets je Markt. Von 266 Signalen erfüllen 99 den Filter, 98 werden ausgeführt. Zwei davon wären ungefiltert durch eine offene Position blockiert gewesen. Der Drawdown auf geschlossenen Positionen fällt von 15,39 auf 7,28 %. Im separaten Lauf 2026 bleiben mit Filter −12,32 USDT und ohne die fünf besten Wochen −22,68 USDT übrig. Bei höchstens fünf aktiven Wochen bleibt der eigene Rest leer.

## Vorgehen

Die durchschnittliche BTC- und ETH-Rendite über 24 Stunden musste eine Stunde vor dem Signal negativ sein. In der letzten abgeschlossenen Stunde mussten beide Kurse steigen. Der Test nutzt den vollständigen Signalbestand vor der Platzvergabe, die Adaptive-Regel aus M19.118, Einstieg in Minute fünf und Ausstieg zum modellierten 15-Minuten-Open. Tatsächliche Tiefe und Losgrößen sind unbekannt. Jedes Zeitfenster startet ohne Positionen und enthält nur darin vollständig abgeschlossene Trades. 2027 bleibt ab Mitternacht Wiener Zeit gesperrt.

Mit den Archiven von M19.118 und M19.123 reproduzierbar über `python transfer130.py /tmp` und `python -m unittest test_transfer130`. Vor der Einschränkung auf den gemeinsamen Zeitraum stimmen alle 257 ungefilterten Transaktionen mit M19.118 überein. Alle 120 Kontoläufe wurden zusätzlich mit der separaten Kontorechnung aus stress125.py abgeglichen.
