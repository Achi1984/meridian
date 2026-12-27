# M20.126–130 · Wie sich ein laufender Long entwickelt

Die Berechnung verwendet die letzte zum Beobachtungszeitpunkt vollständig abgeschlossene Binance-Spotkerze je Coin und BTC. Ein Schlusswert zur UTC-Grenze t gehört zur Viertelstunde unmittelbar davor. Bei einer Abfrage zwischen zwei Grenzen gilt die frühere. Kurse der laufenden Kerze, der spätere Trade-Ausgang und künftige Volumina bleiben unberücksichtigt.

| Nr. | Merkmal | Rechnung |
|---|---|---|
| 126 | Kursbewegung des Coins | Schlusskurs bei t geteilt durch den Schlusskurs eine Stunde zuvor, minus eins |
| 127 | Beschleunigung | Ein-Stunden-Rendite minus Rendite der unmittelbar davorliegenden Stunde |
| 128 | BTC-Bewegung | Ein-Stunden-Rendite von BTC zum selben Zeitpunkt |
| 129 | Relative Stärke | Rendite des Coins minus BTC-Rendite |
| 130 | Volumenverhältnis | Summe der vier jüngsten 15-Minuten-Basisvolumina geteilt durch die Summe der vier davorliegenden Volumina |

Die ersten vier Werte sind Dezimalrenditen oder deren Differenzen. Der fünfte Wert ist ein Verhältnis. Bei fehlenden Kerzen, nicht regulärem Kerzenende oder fehlendem Handel im benötigten Fenster liefert das Modul keinen Wert. Unstimmige Prüfsummen führen zum Abbruch. Die Spotkurse dienen als Indikatoren. Tatsächliche Empfangszeiten sind unbekannt. Die Ausführung erfolgt nach der Signalbeobachtung im separaten Perpetual-Modell.

## Unabhängige Kontrolle

Für ADA, DOGE, ETH, SOL, XRP und BTC wurden 354 Binance-Spot-Monatsarchive von Januar 2022 bis November 2026 gegen ihre SHA-256-Summen geprüft. Der Sammelhash der sortierten Zeilen aus ZIP-Dateiname, Leerzeichen, SHA-256 und LF lautet 750f1fb6fa2519bbaaa411b6ace3169e856a8f874b143733e5c7ef3515f54230. Die bis Ende 2023 verwendeten ZIPs liegen in m19205, die späteren BTC- und ETH-Dateien in m193/cache und die übrigen in m195transfer/cache.

Der Referenzlauf nutzt die Schlusszeit der Börse und Dezimalarithmetik. Geprüft sind sämtliche 30.590 inneren Viertelstunden der 322 ursprünglichen Long-Positionen aus #2949. Die Kontrollrechnung zählt jeden Einstieg nur einmal anhand der 14-bp-Reihe. Alle fünf Merkmale waren an jedem dieser Messpunkte verfügbar. Die größte absolute Differenz lag unter 0,000000000000004.

| Coin | Geprüfte Messpunkte | Fehlend |
|---|---:|---:|
| ADA | 5.700 | 0 |
| DOGE | 5.130 | 0 |
| ETH | 6.175 | 0 |
| SOL | 6.840 | 0 |
| XRP | 6.745 | 0 |

Im Modulordner ausführen. DATA enthält den Archivordner. DECISIONS ist die temporäre Datei decisions.csv aus dem ursprünglichen replay.py von #2949.

```sh
python -m unittest test_features126
python test_features126.py "$DATA" "$DECISIONS"
```
