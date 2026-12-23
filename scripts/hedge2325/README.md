# 120 Stunden mit und ohne ETH-Gegenposition

[Vorabplan #2325](https://github.com/Achi1984/meridian/issues/2325) · [Original #2317](https://github.com/Achi1984/meridian/pull/2317) · [Auswertung](results.csv)

Keine Änderung der Strategie. Nur die Variante ohne ETH bleibt in beiden Zeiträumen bei beiden Größenmodellen im kombinierten Stress positiv. Sie hat auch in beiden Zeiträumen mehr Drawdown. Keine Alternative erfüllt alle Bedingungen.

Je 1.000 USDT Start, getrennte historische Simulationen auf Binance USD-M. Früh Dezember 2021 bis Dezember 2023, spät Januar 2024 bis November 2026. 48 bzw. 45 aktive Wochen, davon 35 bzw. 28 mit Short-Körben, die übrigen Long. Keine Aussage über reine Shorts. Daten schon aus anderen Studien bekannt. 2027 unberührt.

|Block und ETH-Anteil|Netto USDT|Max. DD %|Doppelte Kosten|Ohne fünf|Beides|
|---|---:|---:|---:|---:|---:|
|Früh 100 %|53,87|3,12|35,40|−16,19|−31,81|
|Früh 50 %|85,17|2,92|70,88|2,54|−9,15|
|Früh 0 %|116,79|3,96|106,97|14,11|6,01|
|Früh 50 % bruttonormiert|114,57|3,88|95,04|3,15|−12,42|
|Früh 0 % bruttonormiert|242,88|7,83|221,13|26,80|10,45|
|Spät 100 %|84,46|2,75|72,53|32,10|22,37|
|Spät 50 %|82,63|3,63|73,69|24,86|17,60|
|Spät 0 %|80,49|4,83|74,56|8,78|3,92|
|Spät 50 % bruttonormiert|111,31|4,83|99,10|33,10|23,35|
|Spät 0 % bruttonormiert|164,73|9,53|151,96|16,26|6,47|

Beim ursprünglichen Lauf entfallen früh +113,16 USDT auf die Altcoins und −59,29 auf ETH. Spät sind es +82,82 und +1,64. Beide Beiträge enthalten Gebühren, Slippage und Funding. Separate Konten haben andere Folgegrößen.

## Rechenweg

Identische Einstiege aus #2317 Montag 00 UTC, Ausstieg Samstag 00 UTC. Alt-Nominal je Signal = Minimum aus 1.000, 90 % Kontowert und 1 % Kontowert geteilt durch Distanz, anschließend durch sechs. ETH gleicht den signierten Nettobetrag ganz, halb oder gar nicht aus. Bruttonormiert werden alle Beine so skaliert, dass die Summe ihrer Absolutbeträge dem Vollhedge beim jeweiligen aktuellen Kontostand entspricht. Die Kontostände entwickeln sich getrennt. Das erhöht das Richtungsrisiko und ist keine Anpassung auf gleiches Risiko.

5 bp Gebühr und 5 bp Slippage pro Seite, Funding auf Markkurse nach Einstieg bis einschließlich Ausstieg. Im Stress 20 bp Ausführung je Seite bei unverändertem Funding. Je Kostenstufe fünf beste Netto-Wochen entfernen und Konto inklusive Größen neu durchrechnen. DD stündlich mit kalkulierten Ausstiegskosten und tatsächlichem Modellschluss. Keine Intrastunden-Spitzen. Bei Verletzung der 5-%-Modellmargin bricht die Rechnung ab. Keiner der Läufe löst das aus. Änderung nur bei höherem Netto, höchstens gleichem DD und positivem kombiniertem Stress in beiden Blöcken und Größenmodellen.

Python 3.11+ im Verzeichnis scripts/hedge2325. python3 -m unittest discover -v und python3 hedge.py. Die zehn weeks-Dateien enthalten je Datum und Bein Symbol, Richtung, Distanz, Ein- und Ausstiegskurs, 120 Markkurse und Funding-Ereignisse. Optional python3 freeze.py PFAD_ZU_WEEKEXIT mit entries.csv und vier Archiven aus [Lauf 51394742411](https://github.com/Achi1984/meridian/actions/runs/51394742411). SHA-256 vor Extraktion geprüft. Der PR-Test benötigt keine externen Marktdaten.
