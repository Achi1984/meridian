# M14.16–20 · Was erklärt die Gewinnwochen?

Vorabplan #2414 und unabhängige Vetoprüfung #2415. Reine Offlineforschung auf Basis von #2413. Historische Ergebnisse waren bekannt. Keine unabhängige Bestätigung, keine Freigabe. 2027 bleibt gesperrt.

## Reproduktion

Im Unterordner scripts/m1415 die Archive mit python fetch.py laden. Für die verwendete Fassung siehe dortigen Manifest-Hash. Dann in scripts/m1420 folgende Befehle ausführen.

    python -m unittest discover
    python -m unittest discover -s check1420
    python diagnose.py ../m1415/raw oi.csv
    python portfolio.py ../m1415/raw
    python sensitivity.py ../m1415/raw oi.csv

oi.csv enthält Coin, Einstieg in UTC-Sekunden, Kontraktmenge 65 und 5 Minuten davor. Die Datei enthält die Dezimalwerte ohne überflüssige Endnullen. Für eine neue Erhebung in einer separaten Kopie python oi.py mit targets.csv ausführen. Die Zeitstempel stammen aus dem historischen M14.15-Scan. Der Lader prüft die Deckung mit allen 871 Signalen. Funding und Taker-Käufe stammen aus den USD-M-Archiven, Verkäufe aus Gesamtvolumen abzüglich Taker-Käufe. Die letzte Funding-Abrechnung vor Einstieg dient als Indikator. Es handelt sich um Long-Simulationen von Januar 2025 bis November 2026.

## Ergebnisse lesen

- filters.csv zeigt je 1.000 USDT nominell ohne Portfolio. Drei Fälle ohne verwertbares OI. paired umfasst alle auswertbaren Fälle, veto die zugelassenen, excluded die verworfenen. Mindestens zwei Warnungen aus steigendem OI, positivem Funding und mehr als 55 % Taker-Verkäufen sperren den Einstieg. loss30 zählt Ergebnisse bis einschließlich −30 USDT. Das Veto hält 49 von 99 großen Verlusten zurück, verwirft jedoch auch 180 Gewinner. 2025 und 2026 zeigen unterschiedliche Wirkungen.
- weeks.csv zählt nach ISO-Einstiegswoche in UTC. summary.txt vergleicht die fünf besten Wochen mit 55 Verlustwochen und den übrigen 41 Wochen. btc ist die 24h-Rendite in Prozent. breadth zählt positive 24h-Renditen unter zwölf Coins. vol ist das Signalvolumen geteilt durch den Median der vorigen 96 Kerzen. Mediane über Einstiege. Die fünf besten Wochen liegen alle 2025. Wochen mit mehr Trades bieten mehr Gewinn- und Verlustchancen. Die Gruppenzuordnung ist erst nachträglich bekannt. regime lässt BTC positiv und mindestens acht positive Coins zu.
- portfolio.csv startet jede Variante mit 5.000 USDT. Höchstens fünf gleichzeitige Positionen. Alphabetische Reihenfolge bei Gleichstand. Ab 0,8 Korrelation mit einer offenen Position wird blockiert. Grundlage sind 96 abgeschlossene 15-Minuten-Logrenditen. fixed bis 1.000 USDT, scaled zusätzlich begrenzt auf 50 geteilt durch die Wurzel der Summe quadrierter Renditen und 1 % des letzten Stundenumsatzes. Kein Hebel, verfügbare Mittel begrenzen den Einsatz. dd_pct bewertet alle 15 Minuten inklusive geschätzter Schließkosten. Intrabar-Risiko, Mindestlot und Warteschlange bleiben unberücksichtigt.
- Donchian und SMA verwenden dieselben Größenlimits wie Meridian scaled. Nur das Long-Einstiegssignal wird ersetzt. Für alle gelten die dynamischen 4/8-Stunden-Ausstiege, acht Stunden Mindestabstand je Coin, Monatsgrenzen und 7 bzw. 14 Basispunkte je Seite plus Funding. Die deutlich häufigeren Benchmark-Signale verursachen erheblich mehr Kosten. Der Vergleich gilt nur für diese konkreten Varianten.
- sensitivity.csv ergänzt nach Sichtung der Einzeltests eine weitere Portfolioauswertung. Die ersten acht Zeilen reproduzieren portfolio.csv. Der Marktbreitenfilter senkt den maximalen Rückgang von 14,07 auf 8,57 %, verringert aber das Netto von 886,34 auf 514,21 USDT. Die Spalte ex5 zieht die fünf besten Wochen der jeweiligen Variante rechnerisch ab, ohne Kapital neu zu verteilen. Kein Kandidat bleibt danach positiv.
