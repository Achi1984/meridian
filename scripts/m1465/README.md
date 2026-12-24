# M14.61–65 · Welche Gewinner kostet relative Stärke?

Vorabplan #2441, unabhängige Prüfung der Vergleiche #2442. Historische Forschung auf Basis #2440. Keine Verbindung zu Handelsdiensten. Die Daten enden im November 2026. 2027 bleibt reserviert.

## Entscheidung

Den bisherigen Long-Einstieg beibehalten. Bei 7 Basispunkten je Seite reduziert die Bedingung, gleichzeitig stärker als BTC und ETH zu sein, den maximalen Rückgang in allen drei Körben. Sie reduziert auch in allen drei Körben das Nettoergebnis. Die Bereiche der gepaarten Differenzen umfassen null. Keine gesicherte Überlegenheit. Ohne die fünf besten Wochen wird jede geprüfte Variante negativ.

| Korb | Zeitraum | Basis netto | Beide netto | Maximaler Rückgang Basis → beide | Große Gewinner ausgeschlossen |
|---|---|---:|---:|---:|---:|
| old · 12 Coins | Jan 2023 bis Nov 2026 | 1.019,63 | 495,86 | 20,82 → 16,71 % | 67 von 130 |
| new · 6 Coins | Jan 2023 bis Nov 2026 | 819,38 | 244,71 | 14,87 → 11,03 % | 24 von 51 |
| extra · 6 weitere Coins | Jan 2025 bis Nov 2026 | 354,80 | 45,83 | 10,44 → 7,68 % | 18 von 39 |

Alle Nettobeträge in USDT. Zeiträume überlappen sich, die Konten sind keine voneinander unabhängigen Marktbeobachtungen.

### M14.61 und M14.62

profile.csv beschreibt ausschließlich die gebuchten Long-Einstiege von pause bei 7 bp. big_win ist eine Teilmenge der Gewinner ab 30 USDT netto je 1.000 eingesetzter USDT. Merkmale sind dezimale Renditen, BTC-Volatilität als Wurzel der Summe von 96 quadrierten 15-Minuten-Logrenditen, vorheriger Stundenumsatz in USDT und zuletzt vor Einstieg im Monat abgerechnetes Funding. Der Median der vorherigen 24h-Coinrendite ist für Gewinner in jedem Korb niedriger als für Verlierer. Bei großen Gewinnern ist er dagegen überall höher als bei Verlierern. Das schränkt die Aussagekraft eines pauschalen Ausschlusses stark gestiegener Coins ein.

btc, eth und both vergleichen den Schluss der letzten abgeschlossenen 15-Minuten-Kerze mit dem Schluss 96 Kerzen zuvor. Gleichstand reicht nicht. Negative Renditen können die Bedingung erfüllen. Der Vergleich wirkt vor der Belegung der Plätze. Kein nachträglicher Ausschluss realisierter Verluste. retention.csv zerlegt nachträglich die Wirkung von both. failed_net ist der Basisbeitrag aller abgelehnten Einstiege, other_delta enthält den Rest durch Nachrücker und veränderte Beträge. In Summe scheitern 109 von 220 großen Gewinnern an der Bedingung.

### M14.63

oi.csv nutzt nur old ab 2025. Korrektur aus #2444 · 426 von 429 Einstiegen haben zwei positive OI-Beobachtungen aus M14.20 (Kontraktmenge 65 bzw. 5 Minuten vor Einstieg) sowie Funding. Drei Nullwerte wurden ausgeschlossen. Unter positivem Funding war der Mittelwert je 1.000 bei steigendem OI +4,22 und sonst −0,91 USDT. Bei nicht positivem Funding kehrt sich die Reihenfolge um (+5,75 bzw. +8,15). Kein eigener Filter, keine Hochrechnung auf andere Coins oder Jahre.

### M14.64 und M14.65

switch verlängert nach der 8h-Prüfung bis maximal 16h und räumt bei Bedarf die älteste geeignete Verlängerung wie in M14.60. quality verlangt zusätzlich doppelte relative Stärke des Kandidaten und deren Fehlen beim aktuellen Coin zum selben Zeitpunkt. Gleicher Coin kann sich so nicht selbst ersetzen. Nur zwei, null und ein Positionswechsel in old, new und extra bei 7 bp. Kein Beleg für bessere Auswahl.

extra enthält NEAR, APT, ARB, OP, SUI und AAVE. Alle 138 Coin-Monate sind vollständig. Neue Symbole relativ zu den beiden Körben, kein zeitlich unabhängiger Test. Im Januar 2025 beginnt die Pausenhistorie leer. Danach nur bereits abgeschlossene konfliktfreie hypothetische Signale dieses Korbs aus früheren Monaten gemäß M14.45. old und new verwenden die eingefrorenen Pausen aus M14.45 und die bekannten Monatslücken.

## Abrechnung und Kontrolle

Je Konto 5.000 USDT, 1.000 Reserve, vier Plätze bis 1.000, Korrelationsgrenze 0,8. Ausstiege 4h/8h außer switch und quality. 7 bzw. 14 bp je Seite, Funding separat. Bewertung an Viertelstundenöffnungen. Keine Intrabar-, Liquidations- oder Orderbuchsimulation. Ex-post-Auswahl vollständiger Monate und bekannte Historie begrenzen die Übertragbarkeit.

results.csv enthält Netto, maximalen Drawdown und ex5 nach Abzug der fünf besten ISO-Einstiegswochen ohne Neuverteilung. ref nennt die jeweilige Kontrolle für delta, missed und added. Für quality ist das switch, sonst pause. weekly.csv umfasst je 206 bzw. 101 Kalenderwochen inklusive Randwochen. p05 und p95 sind Perzentile aus 10.000 gepaarten, zirkulären Vierwochen-Blockziehungen bei 7 bp (Seed 2455). Keine Neuberechnung von Kontopfaden. Alle bisherigen pause- und switch-Wochen bei beiden Kostensätzen werden gegen M14.60 geprüft.

## Reproduktion

Python 3.11+, bisherige Archive wie in ../m1460/README.md. In diesem Verzeichnis ausführen. Nur fetch65.py benötigt Netz für monatliche öffentliche Binance-USD-M-Archive. Der separate Forschungszweig research/m14-source65 diente dem einmaligen Datenabruf. SHA256 des Manifests der 323 zusätzlichen Archive ist 7e7d3490053aad3e798988a3e8c8d535c466f8124987f4fff29fb95b1c0c45df.

    python fetch65.py
    (cd raw && sha256sum -c manifest)
    python run65.py ../m1440/raw ../m1415/raw ../m1440/separate/raw raw
    python profile65.py
    python retention.py
    python -m unittest discover
    python -m unittest discover -s check1465

entries.csv ist ein lokales Zwischenprodukt. coverage.csv dokumentiert die zusätzlichen Coin-Monate.
