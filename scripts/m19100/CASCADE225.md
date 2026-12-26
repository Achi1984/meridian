# M19.221–225 · Kursstürze bei BTC und ETH

**Keine belastbare zusätzliche Gewinnquelle.** Bei 14 Basispunkten pro Seite bleibt nach Entfernen der fünf besten Wochen in allen vier Stichproben ein Verlust. Bei 7 Basispunkten bleibt nur BTC im jüngeren Zeitraum knapp positiv. Ob Liquidationen die Kursbewegungen ausgelöst haben, ist unbekannt.

## Verfügbarkeit der Liquidationen

Im vorhandenen Archiv fehlen zeitgestempelte Liquidationsmeldungen für BTCUSDT und ETHUSDT an allen 702 frühen und 1.037 späteren Testtagen. Anzahl und Volumen der Liquidationen bleiben unbekannt. Die fünf Rohdateien in m194ctx enthalten ausschließlich ALGOUSDT. Nach UTC-Empfangstag entfallen 68 Meldungen auf 01.05.2022, 47 auf 01.01.2024, 392 auf 01.04.2026, 47 auf 01.09.2026 und 14 auf 01.12.2026. Nur drei dieser Tage liegen in den Testfenstern. Die vorhandenen OI-Daten, aggregierten Auswertungen und API-Beschreibungen ersetzen keine Ereignishistorie. Eine echte Liquidationsstrategie bleibt ungeprüft.

## Separater Preistest

Binance Spot in USDT. Fällt der Schlusskurs einer gehandelten 15-Minuten-Kerze um mindestens 3 % gegenüber ihrer Eröffnung, erfolgt ein Long-Kauf zum Open 15 Minuten nach Kerzenschluss. Der Verkauf erfolgt genau eine Stunde nach Kauf zum Open. Vor dem Ausstieg entstehende Signale verfallen. Kein Nachkauf. Je Markt, Fenster und Kostenannahme ein eigenes Konto mit 1.000 USDT. Das Kaufbudget inklusive Kaufgebühr ist auf den kleineren Wert aus Kontostand und 1.000 USDT begrenzt. Kosten auf beide Umsätze. Die Open-Preise sind Modellannahmen ohne Nachweis der Markttiefe oder tatsächlicher Füllungen. Keine Optimierung.

Früh umfasst 29.01.2022 bis 31.12.2023, spät 29.01.2024 bis 30.11.2026, jeweils UTC einschließlich. Am 24.03.2023 fehlen je Markt fünf der 67.392 frühen Viertelstunden, weitere fünf haben kein Volumen. Alle 99.552 späteren Viertelstunden sind verfügbar. Keine Interpolation. An keinem Tag fehlte ein benötigter Einstiegs- oder Ausstiegskurs. Keine Kürzung am Fensterende.

| Markt | Fenster | bp je Seite | Signale | blockiert | Trades | Gewinner | Wochen | Netto USDT | ohne Top 5 USDT | realisierter DD |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BTC | früh | 7 | 14 | 1 | 13 | 8 | 11 | 66,03 | −43,04 | 2,93 % |
| BTC | früh | 14 | 14 | 1 | 13 | 7 | 11 | 47,69 | −52,77 | 3,61 % |
| BTC | spät | 7 | 9 | 0 | 9 | 7 | 8 | 148,62 | 2,12 | 1,00 % |
| BTC | spät | 14 | 9 | 0 | 9 | 6 | 8 | 135,73 | −2,08 | 1,28 % |
| ETH | früh | 7 | 33 | 1 | 32 | 17 | 18 | 131,16 | −74,43 | 10,68 % |
| ETH | früh | 14 | 33 | 1 | 32 | 17 | 18 | 85,03 | −100,90 | 12,35 % |
| ETH | spät | 7 | 31 | 4 | 27 | 14 | 21 | 185,62 | −26,29 | 2,91 % |
| ETH | spät | 14 | 31 | 4 | 27 | 14 | 21 | 147,45 | −51,43 | 3,60 % |

Wochen entsprechen aktiven UTC-ISO-Wochen nach Verkaufszeit. Je Zeile entfallen die fünf besten realisierten Wochen ohne Neuberechnung der Positionsgrößen. Der Drawdown erfasst nur abgeschlossene Trades. Verluste während der Haltedauer können höher sein.

## Reproduktion

Mit bestehendem Cache unter /tmp genügen `python cascade225.py` und `python -m unittest test_cascade225`. Ohne Spot-Cache zuerst `python -c 'import panel205 as p; p.acquire()'`. panel205.source erzeugt die öffentlichen Binance-Monats-URLs und prüft die ZIP-Dateien gegen die jeweiligen .CHECKSUM-Dateien. Der Preistest verwendet ausschließlich die 15-Minuten-Archive. cascade225.csv enthält die Zählungen und Ergebnisse, cascadetrades225.csv die Einzelabrechnungen. Der separate Archivbefund erfordert die ursprünglichen m194ctx-Dateien. Fehlen diese, liefert audit eine leere Bestandsliste. Der Preistest bleibt reproduzierbar.
