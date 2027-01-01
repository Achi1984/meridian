# Long und Short bei identischem prognostiziertem Risiko

[Vorabregeln #2327](https://github.com/Achi1984/meridian/issues/2327) · [Basis #2326](https://github.com/Achi1984/meridian/pull/2326) · [Ergebnisse](results.csv) · [Ausfälle je Datum](coverage.csv)

**Keine Umstellung.** In allen 16 Vergleichen bleibt das Netto bei doppelten Ausführungskosten positiv. Ohne die fünf besten Wochen wird es überall negativ. Jede Richtung und jeder Zeitraum startet mit eigenen 1.000 simulierten USDT. Die bereits untersuchten historischen Fenster sind explorativ. 2027 ist gesperrt.

## Ergebnisse

Jeweils Netto nach Gebühren, Slippage und Funding in USDT. DD bezeichnet den höchsten stündlich beobachteten Rückgang in Prozent. Früh Dezember 2021 bis Dezember 2023, spät Januar 2024 bis November 2026. Netto und DD beziehen sich auf normale Kosten. Ohne fünf entfernt je Kostenstufe die fünf besten Wochen der jeweiligen Variante. Stress kombiniert diesen Ausschluss mit doppelten Ausführungskosten.

|Block|Richtung|Wochen|Variante|Netto|DD %|2×|Ohne fünf|Stress|
|---|---|---:|---|---:|---:|---:|---:|---:|
|Früh|Long|10|Referenz|71,34|2,63|67,28|-15,25|-17,30|
|Früh|Long|10|Phase|93,12|2,25|89,51|-5,96|-7,24|
|Früh|Long|10|Volatilität|72,70|2,63|68,71|-15,25|-17,30|
|Früh|Long|10|Beide|94,22|2,25|90,66|-5,96|-7,24|
|Früh|Short|24|Referenz|31,73|2,12|18,82|-11,17|-21,26|
|Früh|Short|24|Phase|22,83|2,08|13,38|-15,62|-22,96|
|Früh|Short|24|Volatilität|38,04|3,26|24,30|-12,92|-24,11|
|Früh|Short|24|Beide|22,92|3,12|12,79|-16,26|-24,74|
|Spät|Long|15|Referenz|33,13|2,04|27,65|-12,12|-15,86|
|Spät|Long|15|Phase|31,91|2,05|27,52|-5,40|-8,62|
|Spät|Long|15|Volatilität|34,82|1,89|29,40|-11,13|-14,79|
|Spät|Long|15|Beide|33,57|2,05|29,24|-4,02|-7,18|
|Spät|Short|20|Referenz|46,95|2,59|38,94|-4,10|-10,01|
|Spät|Short|20|Phase|44,56|2,28|37,98|-3,33|-8,21|
|Spät|Short|20|Volatilität|48,08|2,78|40,14|-4,44|-10,33|
|Spät|Short|20|Beide|45,60|2,54|39,08|-3,76|-8,63|

## Interpretation

* Long verbessert die Kombination das Netto früh deutlich und spät um 0,44 USDT. Früh sind es nur zehn Wochen statt der geforderten zwölf. In neun davon und elf der 15 späteren Wochen steht nur ein Altcoin im Korb. Die relative Gewichtung kann dort nichts ändern.
* Short senkt die Phasenregel den DD in beiden Blöcken und verringert jeweils das Netto. Inverse Volatilität bringt mehr Netto bei höherem DD. Fünf der 24 frühen und zehn der 20 späten Wochen haben nur einen Altcoin.
* Von 93 Wochen fehlen 24 wegen unvollständiger Vorgeschichte einzelner Symbole. Der Ausschluss ganzer Körbe kann gerade junge Coins unterrepräsentieren. Auch die Ausfälle früherer Studien bleiben bestehen. Die Ergebnisse sind wegen neuer Skalierung und anderer Stichprobe nicht direkt mit #2326 vergleichbar.

## Berechnung

Jeweils Montag bis Samstag 00 UTC. In allen Varianten wird das Gesamtnominal nach Volatilität gesteuert. Für 30 gemeinsame tägliche Open-zu-Open-Renditen bis Sonntag 00 UTC berechnen wir die Stichproben-Standardabweichung des signierten Portfolios inklusive ETH und multiplizieren sie mit √5. Das berücksichtigt historische Korrelation. Die Positionen werden auf 10 USDT geschätzte Fünf-Tages-Standardabweichung skaliert. Die gemeinsame Bruttogrenze von 1.000 USDT hat nie gegriffen. Dies garantiert weder gleiche realisierte Verluste noch eine Verlustobergrenze. Keine Wiederanlage.

* Referenz verwendet relative Altcoin-Gewichte aus #2326 bei 1.000 USDT und den vollen ETH-Gegenwert.
* Phase verwendet dieselben relativen Gewichte. BTC über 30 Tage mehr als 5 % in Korbrichtung bedeutet 0 % ETH-Gegengewicht, mehr als 5 % dagegen 100 %, sonst 50 %.
* Volatilität gewichtet Altcoins invers zur jeweiligen 30-Tage-Standardabweichung bei voller Absicherung. Beide kombiniert diese Gewichtung mit der Phasenregel.
* 5 Basispunkte Gebühr und 5 Slippage je Seite auf Ein- und Ausstiegswert, zusammen im Stress 20 je Seite. Funding zu Markkursen nach Einstieg bis einschließlich Ausstieg. Im CSV ist paid positiv bei Belastung. Markbewertung stündlich samt hypothetischer Ausstiegskosten und tatsächlichem Modellschluss. 5 % Modellmargin, keine Intrastunden-Extrema. Kein Abbruch.
* Nur Kandidat bei mindestens zwölf Wochen pro Block, höherem und positivem Netto, höchstens gleichem DD gegenüber der Referenz und positivem kombiniertem Stress in beiden Blöcken der Richtung.

Python 3.11+ in scripts/risk2327. python3 -m unittest discover -v und python3 risk.py. Zehn Wochenpakete unverändert aus #2326 (8957a2cc), sechs Teildateien mit Tageseröffnungen aus [#2307](https://github.com/Achi1984/meridian/pull/2307). Optional python3 freeze.py PFAD_ZU_DAYS_DATEIEN mit den acht in daily.sha256 festgelegten Dateien. Die CI benötigt keinen externen Datenabruf.
