# M14.66–70 · Welche Einstiege schützt ein Filter?

Vorabplan #2444 und Referenzprüfung #2445. Historische Long-Simulation auf #2443. Keine Verbindung zu Handelsdiensten. Die Daten enden am 30. November 2026. 2027 ist gesperrt.

## Entscheidung

Keinen Filter pauschal übernehmen. Der primäre OI-/Fundingfilter bringt im ersten Korb netto 848,19 USDT mehr, kostet im zweiten 106,60 und im dritten 587,46. Für die Differenzen bei 7 bp reichen die 5. bis 95. Perzentile der Blockstichproben von +135 bis +1.551, −730 bis +471 und −1.156 bis −58 USDT. Der Richtungswechsel ist für die Entscheidung wichtiger als das beste Einzelergebnis.

| Korb | Zeitraum | Basis netto | OI netto | Maximaler Rückgang Basis → OI | OI bei 14 bp | OI ohne Top 5 Wochen bei 7 bp |
|---|---|---:|---:|---:|---:|---:|
| old · 12 | 2023 bis Nov 2026 | 1.019,63 | 1.867,81 | 20,82 → 13,24 % | 1.017,82 | 196,48 |
| new · 6 | 2023 bis Nov 2026 | 819,38 | 712,77 | 14,87 → 8,92 % | 308,79 | −121,17 |
| extra · 6 | 2025 bis Nov 2026 | 354,80 | −232,66 | 10,44 → 13,86 % | −518,30 | −920,60 |

Alle Beträge in USDT. Bei gleichzeitig verdoppelten Kosten und Abzug der fünf besten Wochen verliert auch old mit OI 601,91 USDT.

### M14.66 · Erschöpfung

exhaust sperrt bei mindestens 5 % Kursplus über die vorherigen 24 Stunden und einem Schluss mindestens 1 % unter dem Hoch der letzten abgeschlossenen 15-Minuten-Kerze. Von den 220 großen Basisgewinnern fehlen 49 (28, 15, 6). Alle Konten erzielen geringere Nettogewinne als die Basis, das erste wird negativ. Diese Kombination kennzeichnet auch profitable Rücksetzer.

### M14.67 · Open Interest und Funding

oi sperrt bei unverändertem oder fallendem Open Interest (Kontraktmenge 65 und 5 Minuten vor Einstieg) und positiver letzter Funding-Abrechnung vor Einstieg im selben Monat. Fehlende oder nichtpositive OI-Werte und fehlendes Funding lösen keine Sperre aus. Bei 1.966 von 1.970 Kandidaten sind beide Merkmale gültig. Drei Nullwerte bei ENA und SOL und eine fehlende frühere Beobachtung bei BCH sind separat ausgewiesen. Die Claude-Referenz wurde um die Prüfung des jüngeren OI-Werts auf strikte Positivität ergänzt.

Korrektur zu M14.63 in ../m1465 · Bei 426 von 429 Einstiegen sind beide OI-Werte verwertbar. Die 122 bekannten Sperrkandidaten mit −110,59 USDT bleiben unverändert. Die frühere Gruppe ist Teil der Hypothesenbildung. Der Beitrag der Konten 2023–24 verbessert sich in old um 622,72 und in new um 244,39 USDT. Ab 2025 bleibt der Effekt in old positiv, fällt aber in new und extra negativ aus. Keine Neuberechnung der Korbauswahl.

### M14.68–70 · Weitere Filter und Kosten

accel verlangt eine höhere Rendite der letzten abgeschlossenen Stunde als in der Stunde davor. Nur extra verbessert sich (+55,10 USDT). buy verlangt mehr als 50 % Taker-Kaufumsatz am Quote-Umsatz der letzten Stunde. Der einzelne Kaufdruckfilter und all (alle vier Bedingungen zugleich) liegen in jedem Korb unter der Basis. Nur historische Tests, kein Nachjustieren.

Je Variante 5.000 Startkapital inklusive 1.000 Reserve, vier Plätze mit maximal je 1.000, Korrelation und Ausstiege 4h/8h wie pause. Gebühren und Slippage zusammen 7 oder 14 Basispunkte je Seite, Funding separat. Filter greifen vor der Kapitalbelegung, Nachrücker sind möglich. Bewertung alle 15 Minuten, keine Mindestlots oder Intrabar-Ausführungen. Die Monatsauswahl, frühere Einsicht in Ergebnisse und überlappende Marktphasen beschränken die Übertragbarkeit.

- results.csv und weekly.csv enthalten unabhängige Kontosimulationen. ex5 zieht fünf beste ISO-Einstiegswochen ohne Neuverteilung ab. missed_large zählt ausbleibende Basisgewinner ab 30 netto pro 1.000 Nominal bei 7 bp. p05 und p95 betreffen gepaarte Netto-Differenzen zur Basis bei 7 bp, 10.000 zirkuläre Ziehungen in Vierwochenblöcken (Seed 2455). Keine neuen Kontopfade, keine Korrektur für Mehrfachtests.
- profile.csv gruppiert nur ursprüngliche Basis-Trades. Die Gruppen enthalten keine Nachrücker. new und seine Teilperioden überlappen sich. periods.csv trennt die tatsächlichen Kontobeiträge vor und ab Januar 2025 ohne Neustart. coverage.csv zählt Kandidaten vor Platzbeschränkung je Monat.

## Reproduktion

Python 3.11+, Kursarchive wie in ../m1465/README.md. Alle folgenden Befehle in diesem Verzeichnis. Die beigefügte oi.csv enthält die Messwerte für targets.csv ohne überflüssige Dezimalnullen. Jede Zeile enthält Coin, UTC-Einstieg in Sekunden und OI zu beiden Zeitpunkten. Für eine getrennte Neuerhebung targets70.py mit denselben vier Pfaden wie run70.py und danach collect70.py in eigener Kopie ausführen. Nur dieser Abruf benötigt Netz (öffentliche tägliche Binance-USD-M-Metriken aus dem Forschungszweig research/m14-source70).

    python run70.py ../m1440/raw ../m1415/raw ../m1440/separate/raw ../m1465/raw
    python profile70.py
    python check70.py
    python -m unittest discover
    python -m unittest discover -s check1470

entries.csv ist ein lokales Zwischenprodukt. check70.py vergleicht alle 1.530 Basis-Trades mit dem vorherigen lokalen Zwischenprodukt aus M14.65 und 599 gemeinsame OI-Paare mit M14.20. Der Abgleich setzt einen früheren Lauf von run65.py voraus.
