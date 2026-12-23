# Kapitalrotation – Short-Komponente

Historische Simulation nach [Vorabregeln #2306](https://github.com/Achi1984/meridian/issues/2306). Kein Kandidat erfüllt in beiden Blöcken mindestens 30 Trades, positives Netto und positives Netto bei doppelten Ausführungskosten ohne die fünf besten Trades. 2027 bleibt unangetastet. Keine Freigabe für Paper oder Live.

## Vergleich

Pro Woche 1.000 USDT Gesamtnominal ohne Wiederanlage. Mittel je Trade in USDT nach Funding und 5 bp Gebühren plus 5 bp Spread/Slippage je Seite auf tatsächlichen Umsatz. Stress verdoppelt diese Ausführungskosten, Funding bleibt historisch. Die fünf besten Ergebnisse werden je Kostenstufe neu bestimmt. DD ist der größte Rückgang in USDT mit stündlicher Bewertung inkl. Ausstiegskosten. Blöcke und Teilgruppen getrennt lesen.

|Dez 2021–Dez 2023 / Jan 2024–Nov 2026|Netto|DD|2× ohne fünf|
|---|---:|---:|---:|
|Short|9,93 / 24,57|1.085 / 2.005|−21,83 / −29,24|
|BTC Long 50 %|7,03 / 18,35|379 / 882|−6,78 / −7,71|
|ETH Long 50 %|8,05 / 19,20|349 / 900|−6,22 / −7,04|
|Altcoin-Paar|17,23 / 5,00|792 / 2.863|−9,55 / −42,96|

75 bzw. 56 identische Wochen. Der niedrigere DD mit BTC/ETH kann auch aus der halbierten Shortposition stammen. Das Paar neutralisiert nur das geschätzte BTC-Beta zum Einstieg. 30 gemeinsame Tagesrenditen in höchstens 45 Tagen, Shortgewicht = Beta des stärksten Coins geteilt durch die Summe der beiden positiven Betas. Fehlende Betas (65), nichtpositive Betas (56), Fundingprobleme (7) und fehlender Einstieg (1) verhindern den gemeinsamen Vergleich in 129 Wochen. Ausfälle während der Haltedauer sind erst im Rückblick bekannt und können die Stichprobe verzerren.

Schwächster Coin der 30 nach siebentägiger Rendite, stärkster als Long beim Paar. Wöchentlich ab Blockbeginn 00 UTC für 168 Stunden. Rang nach USDT-Umsatz D−8 bis D−2 inkl. BTC über 30 Tage bis D−2 ab +10 % Bulle, bis −10 % Bär. Im späten Block bringt der reine Short im gemeinsamen Vergleich bei Bulle +76,30 (14), Bär −95,89 (12), seitwärts +48,61 (30). Alle drei Teilgruppen scheitern im kombinierten Stress.

Steigende BTC-Dominanz (CMC D−2 gegen D−9), nichtnegatives jüngstes Funding vor D−1 und steigendes Open Interest in Kontrakten (D−2 23:45 gegen Vortag) gemeinsam liefern früh −63,50 (11), spät +177,28 (12) für den Short. Unbekannte Werte qualifizieren sich nicht. Einzelmerkmale in effects.csv sind deskriptiv. Ihre relative Wirkung kehrt sich zwischen den Blöcken um.

## Kontrollrechnungen und Grenzen

* Ohne Anforderungen an ein zweites Bein bleiben 104 bzw. 145 reine Shorts. Kombinierter Stress −0,54 bzw. +17,24. Spät 4.453,70 DD und sechs Einzelpositionen zeitweise mindestens 1.000 USDT im Minus, schlimmster Stand −4.334,96. Keine Margin-, Liquidations- oder Orderbuchtiefensimulation. Die Werte sind keine realisierbare Kontokurve mit 1.000 USDT Startkapital.
* Früheres Universum separat in component.csv. ETH/SOL/XRP bei ursprünglichen 500 USDT short zusammen −188,49 früh und +497,71 spät. original500 ist die Blocksumme, net1000 der Mittelwert bei 1.000 Nominal.
* Binance USD-M USDT Monatsarchive, 932 Symbole mit Umsatz, 512 in den 260 Top-30-Listen. 95 davon mit vorzeitigem Archivende. Das umfasst mögliche Umbenennungen oder Datenlücken. Kein heutiger Aktivfilter. Manuelle Ausschlüsse in select30.py und noncrypto.txt, kein vollständiger historischer Instrumentenstamm. classify.py lieferte keinen verwendbaren Stammdatensatz. Tickerwechsel und Fehlklassifikationen bleiben möglich.
* Letzter belegbarer gemeinsamer Stunden-Open bei vorzeitigem Ende ist eine Annahme mit Rückschau, kein garantierter Abrechnungskurs. LUNAUSDT ab 11.05.2022 nach 39 Stunden +994,68. FTTUSDT bleibt im Ranking, unklare Trades werden ohne Ersatz in gaps.csv ausgewiesen. Funding (Start, Ende] zum stündlichen Mark-Open. Kein Beleg für durchgängige Archivvollständigkeit.

## Reproduktion in scripts/shorts (Python 3.11+)

    cat windows.jsonl.* > windows.jsonl
    cat ranking.csv.* > ranking.csv
    sha256sum -c inputs.sha256
    python -m unittest discover -v
    python study.py
    sha256sum -c outputs.sha256

Die CI rekonstruiert das Ledger und prüft die eingefrorenen Daten. Tagesdaten aus [Lauf 51344183535](https://github.com/Achi1984/meridian/actions/runs/51344183535) als days0.csv bis days7.csv mit archives.sha256 prüfen. Alternativ archive.py für 0 bis 7 neu abrufen. Dann python select30.py /pfad/zu/scripts/rotation/daily.csv aus #2303 (69c1a058d8d5fe3eef8bf3280d08c175adb58c46). Stundenfenster aus [Lauf 51345261008](https://github.com/Achi1984/meridian/actions/runs/51345261008) in Reihenfolge 0 bis 3 oder windows.py für 0 bis 3. Rohartefakte 30 Tage, erneuter Abruf kann abweichen. Frühere Komponente mit python component.py /absoluter/pfad/scripts/pairs aus #2305 (07816fe2dd8ce67e54394fa1902e304547b1d0c1) mit rekonstruiertem ledger.csv und Kursdaten.
