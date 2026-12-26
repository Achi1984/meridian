# M19.166–170 · Wie stabil sind die bisherigen Ausstiegsregeln?

**Entscheidung vom 26.12.2026** Keine zusätzliche Regel aktivieren. Der P-Zusatz zu M19.153 bleibt nach dem vorab definierten Rangverfahren vorn. In der früheren ALGO-Historie verschlechterte er jedoch den einzigen geänderten Verkauf. In der breiteren Stichprobe änderte er nur vier Verkäufe. M19.153 bleibt die Vergleichsregel.

[Vorabplan](https://github.com/Achi1984/meridian/issues/2737) · [Regelstand a43da70](https://github.com/Achi1984/meridian/tree/a43da700f9bfc979a4d4c3e38407b877a34d1285/scripts/m19100) · [Prüfsummen](frozen170.sha256) · [420 Läufe](scores170.csv) · [Rangliste](ranking170.csv)

## M19.166 · 30 Märkte nach Umsatz

Aus dem eingefrorenen OKX-Archiv mit verfügbarer Binance-Vergleichsreihe wurden die ersten 30 Märkte nach USDT-Umsatz am 22.10.2026 übernommen. Der Rangtag ist vom Handel ausgeschlossen. Zeitraum 23.10. bis einschließlich 20.12.2026. Die Auswahl ist auf dieses Archiv begrenzt. Sie bildet keinen vollständigen historischen Börsenbestand ab.

- Bei LIT und VVV fehlen Spotdaten für 56 bzw. 40 mögliche Einstiege. Beide bleiben in der Liste und erhalten keine Handelskennzahl. XRP lieferte kein Signal. Keine Ersatzmärkte.
- 27 aktive Märkte mit 163 Signalen vor Platzvergabe. Alle 489 OI-Prüfzeitpunkte sind belegt. 68 zusätzliche Binance-OI-Tagesarchive wurden mit Prüfsummen ergänzt. 153 ursprüngliche Vierstunden- und 152 OI-Einstiege wurden einschließlich Preis und Haltedauer abgeglichen.
- Die fünf früher geprüften Märkte ETH, SOL, XRP, ADA und DOGE überschneiden sich zeitlich mit M19.164. Gemeinsame Kalenderwochen und der BTC/ETH-Filter begrenzen die Unabhängigkeit.

[Marktabdeckung](universe170.csv) · [Entscheidungsdaten](events170.csv)

## M19.167 · ALGO vor 2024

Im Jahr 2021 gibt es 33 Rohsignale nach den historischen Preis-, Volumen- und Käuferbedingungen. Für keines liegt im eingefrorenen Signalarchiv der erforderliche Minutenpfad vor. Bei 29 fehlen zudem vollständige Funding-Daten für das maximale Achtstundenfenster. Die vier übrigen liegen vor dem ersten verfügbaren [Binance-OI-Tagesarchiv](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/daily/metrics/ALGOUSDT/&max-keys=3) vom 01.12.2021. 2021 bleibt ohne Renditeangabe. Sieben weitere Rohsignale aus 2022 liegen außerhalb der eingefrorenen Stichprobe.

Für 2022 und 2023 liegen 29 und 9 archivierte Signale mit insgesamt 114 vollständigen OI-Prüfpunkten vor. Der erste Einstieg war am 21.03.2022. Acht zusätzliche Monatsarchive für BTC und ETH schließen die Lücken im 28-Tage-Rückblick. Beträge in USDT bei 1.000 Startkapital, 14 Basispunkten je Seite plus Funding. Realisierter Drawdown aus Verkäufen. Offene Verluste können höher liegen.

| ALGO 2022–23 | Positionen | Netto | Ohne fünf beste Wochen | Drawdown |
|---|---:|---:|---:|---:|
| Adaptive | 34 | 81,13 | −238,46 | 13,12 % |
| M19.153 | 34 | 100,38 | −223,74 | 12,92 % |
| M19.161 P | 34 | 56,70 | −238,46 | 13,39 % |
| M19.163 sinkender Käuferanteil | 35 | 88,89 | −235,22 | 13,23 % |
| M19.153 plus P | 34 | 75,95 | −223,74 | 13,18 % |
| M19.153 plus sinkender Käuferanteil | 35 | 88,89 | −235,22 | 13,23 % |
| M19.153 plus beide Bedingungen gleichzeitig | 34 | 100,38 | −223,74 | 12,92 % |

Nur die Position vom 15.06.2022 um 19:50 UTC änderte sich durch den P-Zusatz gegenüber M19.153. Der Nachteil betrug 24,43 USDT. Im getrennten Lauf 2023 schlossen beide mit −35,90 USDT. Die Jahre 2022 und 2023 und der gemeinsame Zeitraum sind überlappende Auswertungen.

[Abdeckung 2021–23](coverage170.csv) · [Frühe Kontoläufe](early170.csv)

## M19.168 und M19.170 · Eingefrorener Vergleich

Die Auswertung importiert die bisherigen Regeln direkt. Keine Schwellenwerte oder Haltezeiten wurden verändert. Die ALGO-Ausführung nutzt die bisherige Minutenlogik. Im Transfer liegt der Einstieg fünf Minuten nach Signal und die Ausführung jedes Verkaufs 15 Minuten nach Entscheid. Je Markt gilt ein eigenes Konto mit 1.000 USDT, einem Long-Platz, 7 oder 14 Basispunkten je Seite und separatem Funding. Die Ergebnisse sind keine gemeinsame Portfolioentwicklung.

Die Reihenfolge richtet sich zuerst nach den sechs historischen ALGO-Prüfungen aus M19.155 und M19.165. Danach zählen die positiven zusätzlichen ALGO-Zeiträume ohne die fünf besten Wochen bei 14 Basispunkten, die Zahl verbesserter Märkte und der Median der Differenzen. Alle Regeln erzielen null positive frühere Zeiträume und eine mediane Marktdifferenz von null. Bei gleichem Ergebnis bleibt die ursprüngliche Reihenfolge erhalten. M19.153, M19.161 und M19.163 werden gegen Adaptive gemessen, alle Zusätze gegen M19.153. Die Prüfungen haben somit unterschiedliche Bezugsgrößen.

| Regel | Historisch bestanden | Besser / schlechter / gleich | Geänderte Verkäufe |
|---|---:|---:|---:|
| M19.153 plus P | 5/6 | 2 / 1 / 24 | 4 |
| M19.161 | 4/6 | 2 / 4 / 21 | 7 |
| M19.153 | 3/6 | 6 / 12 / 9 | 29 |
| M19.153 plus sinkender Käuferanteil | 1/6 | 4 / 5 / 18 | 14 |
| M19.163 | 0/6 | 9 / 9 / 9 | 37 |
| M19.153 plus beide Bedingungen | 0/6 | 2 / 0 / 25 | 2 |

Der P-Zusatz verbessert ZEC um 3,12 und PUMP um 16,91 USDT, verschlechtert ADA um 2,36 USDT. Nur sechs aktive Märkte haben mehr als fünf Verkaufswochen. Kein auswertbarer Restgewinn ist positiv. Bei höchstens fünf aktiven Wochen bleibt das Feld ex5 leer. Der Ausschluss erfolgt nach UTC-Verkaufswoche ohne Neusimulation. Die kurze Stichprobe reicht für keine Freigabe. Der historische erste Rang enthält weiterhin die fünf bereits bekannten ALGO-Fälle.

## M19.169 · Ausführbarkeit

Bei 9 von 123 ALGO-Signalen lag der Umsatz der letzten vollständig abgeschlossenen Minute vor dem simulierten Kauf unter 1.000 USDT. Aus 24 späteren Orderbüchern ergibt sich für Kauf und Verkauf zusammen eine modellierte mediane Preisdifferenz von 0,72 USDT vor Gebühren. Alle Bücher stammen aus einem kurzen Zeitraum außerhalb der historischen Signale. Tatsächliche Ausführungspreise sind damit nicht nachgewiesen. Die Testkosten wurden unverändert gelassen.

[Liquiditätsbericht](LIQUIDITY170.md) · [Historische Umsätze](activity170.csv) · [Orderbücher](depth170.csv)

## Reproduktion

Aus scripts/m19100 mit den bestehenden Archiven unter /tmp ausführen. Die lokale Prüfung vereinheitlicht abschließende Leerzeilen vor dem SHA-256-Vergleich. archives170.py prüft die [76 Ergänzungen](archives170.sha256) offline. Mit dem optionalen Argument --download lädt es ausschließlich fehlende, fest benannte öffentliche Archive und verifiziert sie vor dem Speichern. Für den letzten Schritt ref170.py aus [Claude-Auftrag #2738](https://github.com/Achi1984/meridian/issues/2738) auf PYTHONPATH legen. Geprüft werden Netto, Wochenrest und Drawdown auf denselben Verkaufslisten. Die Sperre beginnt am 31.12.2026 um 23 Uhr UTC.

```sh
python archives170.py /tmp
python coverage170.py /tmp
python study170.py /tmp
python liquidity170.py /tmp
python -m unittest test_*13[05].py test_*14[05].py test_*15[05].py test_*16[05].py test_*170.py
python cross170.py /tmp
```
