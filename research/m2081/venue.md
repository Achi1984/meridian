# M20.90 · Kontrolle des Handelsplatzwechsels

Im 500-USDT-Rotationsteil beträgt der Ergebnisunterschied zwischen dem frühen und späten Fenster bei 14 Basispunkten je Seite **755,65 USDT**. Bei Binance für die fünf alternativen Longs in beiden Zeiträumen verbleiben **751,58 USDT**. Das spricht gegen den Börsenwechsel als Hauptgrund. Es belegt keine Ursache für den verbleibenden Unterschied.

| Modell im jüngeren Zeitraum | Long-Signale | Netto 7 bp | Netto 14 bp | 14 bp ohne fünf beste Wochen |
|---|---:|---:|---:|---:|
| OKX-Signale und OKX-Kurse | 175 | +709,53 | +621,59 | +250,57 |
| OKX-Signale und Binance-Kurse | 175 | +710,50 | +622,56 | +249,13 |
| Binance-Signale und Binance-Kurse | 174 | +705,11 | +617,53 | +244,10 |

Alle Beträge in USDT. Das frühe Fenster vom 29.01.2022 bis 31.12.2023 liefert −83,11 bei 7 bp und −134,06 bei 14 bp. Das späte Fenster umfasst 29.01.2024 bis 30.11.2026 UTC. Nur die Longs auf ADA, DOGE, ETH, SOL und XRP wechseln den Handelsplatz. ALGO-Signale und -Kurse bleiben für den späten Vergleich unverändert. Die Referenzkonten aus M19.205 enthalten die Rotation einschließlich ALGO, ohne den eigenständigen ALGO-Bot.

Im direkten Kurstausch bleiben Einstiege, Coins und Ausstiegszeiten fest. Die Simulation berechnet Gebühren, Funding und spätere Positionsgrößen erneut. Bei 14 bp steigt das Ergebnis so um 0,97 USDT. Bei erneuter Signalauswahl auf Binance liegen 173 Einstiege auf demselben Coin zum gleichen Zeitpunkt wie bei OKX. Die vollständige Umstellung der fünf Longs senkt das Ergebnis gegenüber OKX um 4,06 USDT. Über die reale Ausführbarkeit sagt die Gegenrechnung nichts aus. Die Kostenpauschale und der Kurs zur Fundingabrechnung sind Modellannahmen.

Die Auswertung entfernt fünf positive ISO-Verkaufswochen je Variante ohne Neuberechnung der Größen. Bei den ursprünglichen OKX- und Binance-Läufen sind alle Austrittszeitpunkte und Verkaufsergebnisse gegen controls205.json geprüft. Der Zeitvergleich ist durch unterschiedliche Fensterlängen und Marktbedingungen beeinflusst.

## Wiederholung

Im Ordner research/m2081. OLD verweist auf die historischen Module in scripts/m19100 aus M19.205. DATA enthält controls205.json, m193 und die lokalen Binance-USD-M-Archive aus M19.190. INPUT ist der unveränderte Kandidatenexport aus #2934. Die Referenzdaten sind über SHA-256 fixiert. Der Neuaufbau benötigt NumPy und liest nur historische Dateien. Die fünf Tests benötigen nur Python 3.11 und die gespeicherte Ergebnistabelle.

```sh
export PYTHONPATH=../m20:../m20next:../m2061:$OLD
python venue.py "$DATA" "$INPUT" | diff -u venue.csv -
python -m unittest test_venue
```
