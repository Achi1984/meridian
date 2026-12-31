# TS84–86 · Wie groß ist der Vorteil gegenüber defensiven Alternativen?

[Vorabregeln #3317](https://github.com/Achi1984/meridian/issues/3317) · Stand 31.12.2026 · Historischer Vergleich ohne Parameterwahl

**Bei erhöhten Kosten bleibt im jüngeren Zeitraum fast kein Renditeabstand zu einem einfachen Portfolio mit 50 % Cash.** Aus 1.000 USD wurden bei der ersten Eröffnung 1.389,12 USD mit RE134 und 1.388,58 USD mit HalfCash. Der maximale Rückgang fiel bei RE134 um rund zwei Prozentpunkte kleiner aus.

## 4. Januar 2021 bis 30. November 2026

Erste Eröffnung, geometrische Jahresrendite nach Kosten, realisierte Jahresvolatilität und maximaler Rückgang auf Tagesbasis. Alle Angaben in Prozent.

| Modell | Rendite Basis | Volatilität Basis | Rückgang Basis | Rendite Stress | Rückgang Stress |
|---|---:|---:|---:|---:|---:|
| RE134 | 6,12 | 5,11 | 6,03 | 5,7232 | 6,47 |
| HalfCash | 5,87 | 5,20 | 8,35 | 5,7162 | 8,47 |
| SPY_GLD | 5,58 | 5,29 | 8,57 | 5,4927 | 8,60 |
| RE81 | 4,78 | 5,26 | 8,81 | 4,6879 | 8,88 |

Gegenüber HalfCash fällt der Renditevorsprung im jüngeren Zeitraum bei erster Eröffnung von 24,79 auf 0,70 Basispunkte jährlich. Bei der zweiten Eröffnung bleiben im Stress 0,96 Basispunkte. In beiden Zeiträumen, beiden Kostenstufen und beiden Verzögerungen lagen die Renditen von RE134 höher und die Rückgänge niedriger als bei beiden neuen Kontrollen. Die acht Fälle teilen Kursverläufe. Im früheren Fenster lag die tatsächliche Volatilität von HalfCash bei nur rund 4,52 %. Die Unterschiede in der Anlagequote und im Ertrag aus Cash verhindern eine isolierte Aussage über den Wert des Timings. Die 12-%-Hürde bleibt verfehlt. Keine Handelsfreigabe.

## Aufbau

- TS84 · HalfCash hält je ein Sechstel SPY, QQQ und GLD sowie 50 % Cash. SPY_GLD hält je 50 % SPY und GLD. RE81 hält die drei ETFs zu gleichen Teilen. Jährliche Rückkehr zu den Zielgewichten am ersten oder zweiten Eröffnungskurs. Die Aufteilung gilt innerhalb des jeweiligen Modellportfolios.
- TS85 · Modellkosten aus #2898 pro gehandeltem ETF von 0,35 USD plus 3 Basispunkten, im Stress 0,70 USD plus 6 Basispunkte, inklusive Abschluss. Verzinsung des positiven internen Cashbestands zu DGS3MO abzüglich 0,5 Prozentpunkten, mindestens null, mit Kalenderabstand und 365 Tagen. Der Zinssatz folgt dem Original mit zwei Handelstagen Verzögerung.
- TS86 · Unveränderte Risikoanpassung aus #3312. Ziel 5 % mit 252 Tagesrenditen bis einschließlich t−2, ohne Hebel, übriges Kapital außerhalb des Modellportfolios unverzinst. Zusätzliche Umsatzkosten von 10 oder 20 Basispunkten. Die Historie beginnt je Ära neu. Die Auswertung nach Vorlauf umfasst 05.01.2016 bis 31.12.2019 und 04.01.2021 bis 30.11.2026.

## Prüfung und Wiederholung

Im Verzeichnis ts84 mit Python 3.12, pandas und numpy ausführen.

    python controls.py > /tmp/ts84.csv
    diff results.csv /tmp/ts84.csv
    python -m unittest -v

Alle 11.980 rekonstruierten RE81-Tageswerte wurden gegen ../ts61/daily.csv.gz geprüft, Toleranz 0,0000001 USD. Die 16 RE134- und RE81-Ergebniszeilen stimmen mit ../ts71/comparison.csv überein. Fünf Tests prüfen zusätzlich Gebühren, Liquidation, Zinsen und fehlende Eröffnungskurse.

inputs.csv.gz enthält 2.995 Handelstage mit bereinigten Schlusskursen, benötigten Eröffnungen und verzögertem Zins. Zum Neuaufbau engine.py im ursprünglichen research/re131140 aus #2898 (c28b9ca54ccaf4058395e75e0ddfefefc7154d4d) samt dortigen Originaldateien prices.parquet, rates.csv und btc.csv bereitstellen. Der ursprüngliche Lader kontrolliert die Hashes. Von dort aus python /pfad/zu/ts84/extract.py /tmp/inputs.csv ausführen und mit gzip -n -9 komprimieren. controls.py kontrolliert den SHA-256-Wert der entpackten Daten.
