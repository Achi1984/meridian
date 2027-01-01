# BTC81–90 · Erkennt das aggressive Handelsvolumen echte Ausbrüche?

[Vorabregeln #3561](https://github.com/Achi1984/meridian/issues/3561) · [Vergleich](comparison.csv) · [Signale](events90.csv) · [Fehlausbrüche](failure.csv) · [Körbe](portfolios.csv)

**Ergebnis** · Der vorab festgelegte Rückvergleich 2024 scheitert. Die Bestätigung kostet beim stärkeren Korb 2,03 Prozentpunkte. In den bereits ausgewerteten Perioden 2025 und 2026 hilft sie um jeweils rund 0,58 Punkte. Die bessere relative Stärke bleibt interessant, doch nur 2026 liegt der bestätigte Korb im Plus. Kein Freigabegrund.

| Zeitraum | Nachzügler | Stärkere | Stärkere bestätigt | Stärkere mit frühem Ausstieg |
|---|---:|---:|---:|---:|
| 2024 | −1,19 % | +0,08 % | −1,95 % | −1,05 % |
| 2025 | −1,53 % | −1,45 % | −0,88 % | +0,09 % |
| Jan–Nov 2026 | −0,05 % | +0,89 % | +1,47 % | −0,08 % |

Die Angaben sind simulierte Kontorenditen. Für jede Spalte und Periode wird ein eigenes Konto mit 1 % gemeinsamer Margin pro Signal, 3× Hebel und 11 Basispunkten je Seite gerechnet. Keine Kelly-Gewichtung in dieser Tabelle. Beim Stress mit 22 Basispunkten liegen die bestätigten Ergebnisse bei −2,09 %, −1,00 % und +1,34 %.

## BTC81–85 · Regeln und Daten

1. BTC-USDT am UTC-Tagesanfang strikt über bzw. unter den letzten 20 Tageseröffnungen. Mindestens vier Tage Abstand. Gleicher Kalender und gleiches Universum wie [BTC71](../btc71-80/README.md). Je Jahresfenster eigener Start. 2024 als zusätzlicher Rückvergleich nutzt ein bereits bekanntes Universum. Keine unabhängige Vorwärtsprüfung.
2. Um 00:15 UTC werden ETH, DOGE, SOL, STX, 1000PEPE und ALGO nach ihrer Bewegung seit 00:00 relativ zu BTC geordnet. Bei Short bedeutet eine stärkere Abwärtsbewegung mehr Stärke in Signalrichtung. Die besten drei teilen sich den Einsatz. Gleiche Werte folgen der genannten Reihenfolge.
3. Bestätigung nur bei weiterhin überschrittener Grenze und mehr als 50 % aggressiven Käufen bei Long bzw. weniger als 50 % bei Short. Verwendet werden die Summen der USDT-Umsätze und [Taker-Kaufumsätze](https://github.com/binance/binance-public-data) der drei vollständig vergangenen Fünfminutenintervalle. Das misst ausgeführte Trades. Historische Orderbuchtiefe, Warteschlangen und Empfangszeiten sind unbekannt.
4. Einstieg um 00:20, Haltezeit 72 Stunden. Funding und Kosten wie bei BTC71, simulierte Stressschwelle 0,5 % des Markwerts einschließlich Kosten. Ergebnisse auf die isolierte Margin in portfolios.csv. Die Diagnose failed72 schaut genau 72 Stunden nach dem BTC-Signal auf den BTC-Kurs, 20 Minuten vor dem regulären Ausstieg. Sie beeinflusst weder Rang noch Einsatz.
5. Von 122 Signalen entfällt nur der 26. Juni 2026 wegen der bekannten Lücke bei den Markpreisen im Haltefenster. Dieser Ausfall ist erst rückblickend bekannt. Es wird kein Ersatzsignal erzeugt. Die [229 zusätzlichen Monatsarchive](sources90.txt) ergänzen 439 vorangegangene Archive. Offene Positionen werden nicht ins nächste Jahr getragen.

## BTC86–90 · Diagnose

- Bei 24 von 61 bestätigten Ereignissen stand BTC nach 72 Stunden wieder auf der Grenze oder auf der falschen Seite. Bei abgelehnten waren es 20 von 60. Das entspricht 39,3 % gegenüber 33,3 %. Die kleinen Gruppen lassen keine verlässliche Rangfolge zu. Das BTC-Ereignis ist vom Gewinn des Altcoin-Korbs zu unterscheiden.
- 2024 verlor die Bestätigung in beiden Richtungen. Long erreichte −0,27 % und Short −1,69 %. 2026 lagen Long bei +1,23 % und Short bei +0,24 %. Diese Teilkonten werden getrennt wiederangelegt.
- Für die Gewinnsicherung wird pro Coin ab fünf Minuten nach Einstieg die hypothetische Nettorendite einschließlich bisherigem Funding beobachtet. Fällt sie auf höchstens die Hälfte des bisherigen positiven Höchstwertes, erfolgt der Ausstieg eine Fünfminutenstufe später, spätestens zum regulären Ende. Stressverluste haben Vorrang. Die Regel wird getrennt von der Bestätigung getestet. Im Basisfall endeten 342 von 363 Einzelpositionen vorzeitig durch die Regel. Die häufigen Ausstiege schwächten 2024 und 2026.
- Ohne das beste bestätigte Ereignis liegen die bestätigten Kontorenditen bei −2,41 %, −1,24 % und +0,29 %. Keine Anpassung an diese Diagnose.

### Reproduktion

Im vollständigen Checkout mit Python 3.11+, pandas, NumPy und curl `sh research/btc81-90/run.sh`. Bei leerem Cache für 2024 optional vorher im Paketordner `PYTHONPATH=../btc02-10 python -c "from archives90 import urls,pin; from concurrent.futures import ThreadPoolExecutor; list(ThreadPoolExecutor(8).map(pin,urls()))"`. Die vorhandenen Prüfsummen bleiben maßgeblich. Fünf Tests plus Abgleich von 24 früheren Renditen und beiden Ereignislisten. Optional references90.py mit dem PYTHONPATH aus run.sh und den Referenzen [Copilot #3565](https://github.com/Achi1984/meridian/pull/3565), Stand 30c2c638bae49ffca5f5b235d0ca7ba45b60eefe, und [Claude #3563](https://github.com/Achi1984/meridian/actions/runs/53165161189). Übereinstimmung bei 2.000 künstlichen Fällen, 122 Bestätigungen und 1.452 Ausstiegspfaden einschließlich Kontrollgruppe und beider Kostenszenarien.
