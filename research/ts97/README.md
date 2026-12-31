# TS97–98 · Was tragen die beiden Regeln von RE134 bei?

[Vorabfestlegung #3339](https://github.com/Achi1984/meridian/issues/3339) · 31.12.2026 · Historische Diagnose ohne Auswahl einer neuen Strategie

**Die variable ETF-Quote reduziert im jüngeren Zeitraum die größten Rückgänge. Der Renditevorsprung von RE134 gegenüber der festen Quote mit separatem Cash-Teil verschwindet unter höheren Kosten.** Bei 1.000 USD Startwert enden die beiden Modelle im jüngeren Stresstest zur ersten Eröffnung bei 1.389,12 bzw. 1.395,22 USD. Der Rückstand beträgt 6,10 USD.

## 4. Januar 2021 bis 30. November 2026

Erste Eröffnung, geometrische Rendite pro Jahr und maximaler Rückgang in Prozent nach Modellkosten.

| Variante | ETF-Quote | BTC-Regel | Rendite Basis | Rückgang Basis | Rendite Stress | Rückgang Stress |
|---|---|---|---:|---:|---:|---:|
| E0B0 | fest | aus | 5,958 | 8,338 | 5,802 | 8,455 |
| E0B1 | fest | an | 5,951 | 8,305 | 5,794 | 8,429 |
| E1B0 | variabel | aus | 6,043 | 5,853 | 5,639 | 6,311 |
| E1B1 · RE134 | variabel | an | 6,115 | 6,029 | 5,723 | 6,469 |

TS97 hält bei allen vier Rechnungen den separaten 50-USD-Bestand von RE134 aufrecht. Ohne BTC-Regel bleibt dieser Betrag verzinstes Cash. Die feste ETF-Quote investiert bei der jährlichen Neugewichtung 50 % des restlichen Teilportfolios zu gleichen Teilen in SPY, QQQ und GLD. Damit beträgt das erste ETF-Ziel vor Gebühren 475 USD. Beim bisherigen HalfCash in TS84 sind es 500 USD, denn dort gibt es keinen separaten 50-USD-Bestand. Dies erklärt die unterschiedliche Vergleichsbasis. Bei variabler Quote und aktiver BTC-Regel gelten unverändert die Originalvorgaben aus #2898.

TS98 berechnet den Beitrag einer Regel jeweils mit und ohne die andere Regel. Im jüngeren Basisfall bringt BTC bei variabler ETF-Quote +0,072 Prozentpunkte Rendite pro Jahr, bei fester Quote −0,007. Die Differenz von +0,079 misst die Wechselwirkung. Im Mittel beider Reihenfolgen entfallen +0,124 Prozentpunkte auf die ETF-Regel und +0,032 auf BTC. Bei Stress sind es −0,117 und +0,038. Auch zur zweiten Eröffnung kehrt sich der gesamte Renditevorsprung im jüngeren Stressfall um.

Im früheren Zeitraum (05.01.2016 bis 31.12.2019) betrug der gemittelte BTC-Beitrag je nach Kosten und Eröffnung +3,66 bis +3,75 Prozentpunkte, im jüngeren nur +0,032 bis +0,044. In allen acht verbundenen Fällen fällt der maximale Rückgang von RE134 kleiner aus als bei E0B0. Im jüngeren Zeitraum fiel er mit variabler ETF-Quote ohne BTC noch kleiner aus als mit BTC. Volatilität und investierte Quote unterscheiden sich trotz gleichem 5-%-Ziel. Die Unterschiede schließen den Einfluss der Risikosteuerung ein. Keine Kausalaussage, unabhängige Bestätigung oder Freigabe.

## Reproduktion

- Python 3.12 mit pandas und numpy. Hier python decompose.py und python -m unittest ausführen. Die Rechnung verwendet die Tagesverläufe in paths.csv.gz und unverändert die Risikosteuerung von TS71 einschließlich 252 Beobachtungen bis t−2, 10 bzw. 20 Basispunkten Zusatzkosten und unverzinstem externen Cash. Modellkosten sowie Verzinsung der internen Cashbestände stammen aus #2898. Alle 11.980 Tageswerte der vollständigen RE134-Konfiguration müssen exakt den gespeicherten Werten aus TS61 entsprechen.
- cases.csv enthält 32 Einzelrechnungen. effects.csv zeigt die Differenzen in Prozentpunkten für Rendite, Volatilität und Rückgang sowie in USD für das Endvermögen. E bezeichnet die ETF-Regel und B die BTC-Regel. Ein negativer Rückgangsbeitrag bedeutet einen kleineren Verlust. Die mittleren Beiträge teilen die Wechselwirkung gleich auf und ergeben zusammen den Abstand E1B1 minus E0B0.
- Zum Neuaufbau separate Kopie von #2898 bei c28b9ca54ccaf4058395e75e0ddfefefc7154d4d mit Originalquellen gemäß ../ts61/README.md verwenden. Im Verzeichnis research/re131140 python /pfad/zu/ts97/extract.py /tmp/ts97.csv starten, dann gzip -n -9 -c /tmp/ts97.csv in eine neue Datei umleiten. Den SHA-256-Wert des unkomprimierten Inhalts mit decompose.py abgleichen. Der Originalcode und die Eingangsdaten bleiben unverändert.
