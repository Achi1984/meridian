# M20.61–70 · Unabhängige Nachrechnung

Die Gegenrechnung liest nur die vorab fixierten Kandidaten und Einzelrenditen aus #2934. Sie verwendet Dezimalarithmetik und berechnet bei jedem Eintritt den verfügbaren Kontostand aus allen vorherigen Verkaufsbuchungen. Die noch ausstehenden Teilverkäufe binden das reservierte Nominal. Das gemeinsame Limit von 500 USDT gilt für ALGO zum Einstiegskurs. Bei zwei Anforderungen ist die Zuteilung nach größten Resten gleichbedeutend mit der ganzzahligen Rundung des exakten Anteils für das ALGO-Konto, wobei ein halbes Los zu dessen Gunsten gerundet wird.

Der Abgleich prüft Zeitraum, Kostenstufe, Teilkonto, Symbol, Eintritt, Austritt, Nominal und Nettoergebnis für jede Verkaufsbuchung. Toleranz für Nominal und Netto jeweils 0,000001 USDT. Alle 3.944 Buchungen stimmen überein. Teilverkäufe und Kostenläufe zählen separat. Die 1.100 Buchungen der Ausgangsvariante entsprechen auch dem separaten Journal aus #2934.

| Variante | Buchungen | 2022–23 bei 14 bp | 2024–November 2026 bei 14 bp |
|---|---:|---:|---:|
| Feste Ausgangsvariante | 1.100 | −84,04 | +975,10 |
| ALGO-Limit | 1.100 | −102,96 | +800,67 |
| Ohne ALGO in der Rotation, Reserve | 872 | −100,34 | +797,55 |
| Ohne ALGO in der Rotation, volle Quote | 872 | −240,37 | +1.241,37 |

Netto in USDT bei 1.000 USDT Startkapital. Diese Kontrolle bestätigt die Zuteilung und Buchungsrechnung. Die zugrunde liegenden Einzelrenditen sind gemeinsame Eingaben. Offene Bewertungen, Handelsausführung und die Korrelationsregel werden hier nicht geprüft.

Im Modulordner ausführen. INPUT bezeichnet m20detail.json, BASELINE die ursprüngliche m20fixed.csv und OUT den Ordner mit fixed.csv, limit.csv, cash.csv und full.csv.

```sh
python -m unittest test_check61
python check61.py "$INPUT" "$BASELINE" "$OUT"
```
