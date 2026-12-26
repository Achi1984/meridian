# M19.169 · Liquidität von ALGO bei 1.000 USDT

**Für 9 von 123 Signalen lag der Umsatz der letzten abgeschlossenen OKX-Minute unter dem Zielbetrag.** Alle 24 separat beobachteten Orderbücher hätten rechnerisch genügend Tiefe geboten. Sie stammen aus einem einzigen kurzen Zeitfenster nach Ende der Signalhistorie. Die historische Ausführbarkeit bleibt offen. Keine Änderung der Handelsregeln.

## Historische Aktivität

Zeitraum der Signale vom 21.03.2022 bis 20.12.2026. Volumen in USDT. Das Signal liegt bei t und der modellierte Einstieg bei t + 5 Minuten. Die Minutenwerte stammen aus dem archivierten Quote-Umsatz des OKX ALGO-USDT-SWAP. Die Binance-Futures-Daten dienen nur als Marktvergleich.

| Markt und Fenster | Minimum | Median | Unter 1.000 |
|---|---:|---:|---:|
| Binance 24 Stunden vor t | 5.596.434,54 | 57.718.569,63 | 0 |
| Binance letzte 15 Minuten vor t | 80.973,73 | 1.311.822,39 | 0 |
| OKX fünf Minuten vor Einstieg | 3.076,24 | 62.825,66 | 0 |
| OKX letzte Minute vor Einstieg | 7,36 | 12.958,98 | 9 |
| OKX Einstiegsminute, nur rückblickend | 173,59 | 9.674,77 | 6 |

Die Einstiegsminute war bei der Kaufentscheidung noch offen. Der Umsatz zeigt bereits gehandelte Mengen. Er misst die noch verfügbaren Kauf- und Verkaufsangebote nicht. In m194ctx/matched.csv sind nur 4 von 115 Einträgen mit beiden Liquidationsfeldern belegt. Fehlende Angaben werden nicht als null gewertet.

## Sichtbare Tiefe und modellierte Preise

Das Archiv enthält 23 Einzeldateien in m194/depth und einen zusätzlichen Buchstand in m194/book. Die 24 unterschiedlichen Zeitpunkte reichen am 26.12.2026 von 17:24:46,805 bis 17:29:10,555 UTC. Das entspricht weniger als fünf Minuten. Die beobachteten Preisstufen und Mengen erlauben eine statische Modellrechnung. OKX-Kontraktgröße laut spec.json 10 ALGO, Losgröße ein Kontrakt.

Je Zeitpunkt werden höchstens 1.000 USDT vor Gebühren über die sichtbaren Briefkurse verteilt und dieselben Kontrakte rechnerisch sofort über die Geldkurse verkauft. Kursreferenz ist die Mitte aus bestem Geld- und Briefkurs. Die Menge wird auf ganze Kontrakte abgerundet. Bei unzureichender Tiefe bleibt die Kostenschätzung leer. Alle 24 Bücher reichen für beide Seiten. Kaufbeträge von 999,04 bis 999,99 USDT.

| Größe in Basispunkten | Minimum | Median | Maximum |
|---|---:|---:|---:|
| Beobachteter Spread | 0,92 | 0,92 | 2,77 |
| Zusätzliche Tiefe Kauf ab bestem Brief | 0,56 | 3,06 | 4,53 |
| Zusätzliche Tiefe Verkauf ab bestem Geld | 0,99 | 2,68 | 6,18 |
| Kauf gegenüber Kursmitte | 1,02 | 3,78 | 5,45 |
| Verkauf gegenüber Kursmitte | 1,45 | 3,59 | 6,64 |
| Gemeinsam je Buch inklusive Spread | 5,67 | 7,21 | 8,85 |

Die modellierte Preisdifferenz beider Seiten beträgt im Median 0,72 USDT. Einzelmediane sind nicht additiv. Gebühren, Funding, Latenz, Stornierungen, spätere Preise und Rückwirkungen eigener Orders sind nicht enthalten. Die 7,21 Basispunkte beziehen sich auf beide Seiten zusammen. Ein zusätzlicher pauschaler Aufschlag auf bereits inklusive Slippage gerechnete Backtests könnte Kosten doppelt zählen.

## Reproduktion

Im isolierten Auswertungsverzeichnis mit Python und lokalem Archiv ausführen.

    python liquidity170.py /tmp
    python -m unittest test_liquidity170

[activity170.csv](activity170.csv) enthält die historischen Zeitfenster. [depth170.csv](depth170.csv) enthält die Buchrechnungen. Der Code prüft die 123 Signalzeiten aus m195relative/replay, rekonstruiert den Binance-Umsatz aus m194/cache und prüft Minimum und Median gegen liquidity.csv. Er liest die bestätigten OKX-Minuten aus m195/chunks. Für das Buchmodell sind m194/depth und m194/book erforderlich. Keine externe Verbindung, keine Order und keine Daten ab Jahreswechsel Wien.
