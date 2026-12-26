# M18.25 · Ausführung der 80 vorab gezogenen Binance-Positionen

Die Stichprobe aus M18.24 enthält zehn Buchungen je Zeitraum und Ranggruppe. Sie bildet die tatsächlich gehandelten Häufigkeiten nicht ab. Der folgende Test bewertet den Kandidaten bei einfachen Kosten auf unveränderten Ausführungszeitpunkten. Keine Hochrechnung aufs Gesamtkonto.

## Handelsdaten und Preisstress

Für jede Buchung werden ab dem ursprünglich angesetzten Einstieg, Teilkauf und Schlusskauf die gleichgerichteten aggressiven Trades in der jeweiligen UTC-Minute summiert. Ein Short verkauft gegen bestehende Geldgebote, beim Rückkauf steigt der Vergleichspreis zulasten des Shorts. Die letzte benötigte Transaktion wird nur mit ihrer Restmenge berücksichtigt. Die zwei Gegenrechnungen nehmen den mengengewichteten Preis oder den bis zur Deckung ungünstigsten Preis. Die Zusatzbelastung je Teilauftrag entspricht nur dem positiven Überschuss des beobachteten Preisnachteils einschließlich 0,1 % Kosten auf das beobachtete Nominal über die gesamte ursprüngliche Kostenbuchung dieser Seite. Finanzierung, Zeitpunkte, Stops und Größen bleiben fest. Günstigere Ausführungen bringen keine Gutschrift.

- 80 von 80 Einstiegen, 23 von 24 Teilkäufen und alle 80 Schlusskäufe hatten innerhalb einer Minute ausreichend richtungsgleichen Umsatz. Beim AMBUSDT-Teilkauf am 05.08.2023 stehen dem Bedarf von 4.660,42 nur 1.804 Einheiten gegenüber. Diese Buchung bleibt als unvollständig markiert.
- Bis zur Mengendeckung verstrichen bei den Einstiegen im Median 4,415 und maximal 58,563 Sekunden. Auf den 79 vollständigen Positionen fiel der Nettogewinn bei Belastung mit dem ungünstigsten beobachteten Preis von 16,32 auf 16,09 USDT. Mit dem mengengewichteten Preis verbleiben 16,13 USDT. Das ist keine untere Schranke. Transaktionen anderer Teilnehmer garantieren weder einen eigenen Fill noch die zeitgleiche Verfügbarkeit dieser Liquidität.
- 16 von 18 zeitnahen ersten Geldgeboten aus M18.24 deckten die geplante Stückzahl. Vier hätten zusätzliche Belastungen von insgesamt rund 0,081 USDT ergeben. Separater Vergleich, keine Addition zur Handelsdatenrechnung. Bei 55 höchstens 60 Sekunden alten Tiefenbeobachtungen vor Einstieg erreichte das geplante Nominal im Median 0,027 % und maximal 0,215 % der Geldtiefe bis −1 %. Eigener Impact und der exakte Gang durch das Orderbuch bleiben unbeobachtbar.

## Stückelung

Die Mengen aller aggregierten Trades des abgeschlossenen UTC-Vortags ergeben per größtem gemeinsamem Teiler auf acht Dezimalstellen ein empirisches Mengenraster. Die geplante Stückzahl wird zum diagnostischen Vergleich abgerundet. Das kleinste Nominal fällt von 10,79 auf 10,61 USDT. Bei 13 von 24 Teilkäufen ist die abgerundete Anzahl an Rastereinheiten ungerade. Eine exakte Halbierung ist auf diesem Raster unmöglich. Die Preisstressrechnung oben verwendet weiterhin die eingefrorenen Stückzahlen.

Die [Binance-Regel vom 24.02.2021](https://www.binance.com/en/support/announcement/detail/1d762daf60dd417f9d8a05d44b06a25c) nennt 5 USDT. Alle 80 Einstiege liegen über dieser Referenz. [Spätere symbolabhängige Anpassungen](https://www.binance.com/en/support/announcement/detail/47fcf9ed148e485c8f467f9c867c0a35) verbieten einen pauschalen Rückschluss auf die gültigen Mindestwerte. Ohne tägliche exchangeInfo-Snapshots bleiben tatsächliche Mindestmengen und Schrittweiten unbestätigt. Das beobachtete Raster kann gröber als die erlaubte Stückelung sein.

## Reproduktion

Vor jedem Zugriff Datum Europe/Vienna prüfen, ab 01.01.2027 ohne Auswertung stoppen. Im Verzeichnis neben m1824, m1823 und v44 mit lokalen Vorläuferdaten zuerst python quotes.py --fetch, dann python grid.py und python check.py. Quellen sind öffentliche Binance-USD-M-Tagesarchive unter https://data.binance.vision/data/futures/um/daily/aggTrades/ und die M18.24-Stichprobe. fills.csv und grid.csv enthalten SHA-256 der ZIP-Dateien. execution.csv fasst die 80 Positionen zusammen. b ist 0 für 2021–23 und 1 für 2024–26, band 0 bis 3 bezeichnet 31–50, 51–100, 101–150 und 151–200. Angaben in USDT, Zeiten in Millisekunden. Leere Felder bedeuten fehlende Beobachtungen.
