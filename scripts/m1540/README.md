# M15.36–40 · Wann lohnt sich der Ausstieg?

**Entscheidung vom 24.12.2026** · Keine Freigabe. Die Warnung hilft im historischen Vergleich mit Halten. Die zusätzliche Auswahl nach Listingtag bringt gegenüber dem generellen Ausstieg nur 11,75 USDT und bleibt statistisch unsicher. Ohne die fünf besten Wochen verlieren alle Varianten. Der Wiedereinstieg verschlechtert das Ergebnis.

[Vorabplan #2486](https://github.com/Achi1984/meridian/issues/2486) · [Claude #2487](https://github.com/Achi1984/meridian/issues/2487) · [Archivlauf](https://github.com/Achi1984/meridian/actions/runs/51669268242) · [Übersicht](summary.csv) · [45 Kontoläufe](runs.csv)

## M15.36 · Ein gemeinsames Konto

Bekannte 112 Short-Einstiege aus [M15.30](../m1530/README.md) am Binance-Tag 30. Gleicher UTC-Tag bedeutet keine sekundengleiche Erstnotierung. Die Warnung kombiniert einen Kursanstieg um mindestens 5 % in drei Stunden mit fallendem Open Interest und nicht positivem Funding. Ausführung am nächsten Stundenopen, vorrangiger Nettostopp von 10 %, maximal 120 Stunden. Start 5.000 USDT, vier Plätze zu 250 USDT, regulär 7 Basispunkte je Seite inklusive modellierter Slippage. Kein Platzkonflikt im Basislauf. Beträge in USDT nach Kosten und Funding.

| Ausstieg bei Warnung | Netto | Max. Rückgang | 2× Kosten | Ohne 2025 | Ohne Top 5 | Gesamtstress |
|---|---:|---:|---:|---:|---:|---:|
| Nie |506,01|7,30 %|486,12|182,38|−293,82|−351,96|
| Immer |726,81|4,39 %|703,55|207,74|−96,56|−337,92|
| Unterschiedliche Tage |738,57|4,15 %|715,69|228,82|−81,15|−303,48|
| Nur Binance zuerst |689,23|5,48 %|666,97|199,38|−110,59|−334,02|
| Unterschiedliche Tage mit Wiedereinstieg |552,17|6,88 %|528,18|178,29|−281,59|−357,45|

[Intervalle](comparisons.csv) aus 5.000 gepaarten zirkulären Vierwochenblöcken, Seed 1520, inklusive Leerwochen. Unterschiedliche Tage gegenüber Halten +0,888 je Woche (95 % von +0,177 bis +1,867), gegenüber immer +0,045 (−0,362 bis +0,452). Der Vergleich mit Halten wiederholt rechnerisch den bekannten Effekt der 65 abweichenden Listingtermine. Er ist keine unabhängige Bestätigung.

## M15.37 · Zwangskäufe vor der Warnung

[Stundenpaare](pairs.csv) · [Vergleiche](matched.csv) · [Archivstatus](coverage.csv). Sechs von 21 Warnungen liegen im verfügbaren Zeitraum. Von 54 angefragten Kontrollstunden aus dem CryptoHFTData-Archiv sind 41 lesbar. In den drei Stunden vor der Warnung werden die empfangenen Binance-BUY-Liquidationsmeldungen den jeweils drei Stunden davor gegenübergestellt. Nur die zeitlich entsprechenden Stunden mit beidseitig lesbaren Dateien zählen. Ereignis im Fenster und Empfang vor dessen Ende sind erforderlich. Keine Annahme über fehlende Stunden. Die Kontrollstunden wurden nach Zeit gewählt und können selbst volatil sein.

| Coin | Stundenpaare | Vor Warnung | Kontrolle |
|---|---:|---:|---:|
| XAN |3|6|1|
| TRUST |3|10|2|
| 0G |3|14|2|
| JCT |3|12|2|
| ZKP |2|13|2|
| MOONSHOT |0|–|–|

55 zu 9 Meldungen in jeweils 14 Stunden. Median der fünf coinweisen Differenzen +3,33 Meldungen pro Stunde. Exakter zweiseitiger Vorzeichentest auf Coin-Ebene p = 0,0625, durch vollständige Kombination aller Vorzeichen und Claudes unabhängige Binomialrechnung geprüft. Nur vollständige Paare ergeben 42 zu 7, vier Coins, p = 0,125. Zur gleichen Uhrzeit am Vortag 42 zu 16, zwei Tage vorher 46 zu 9. Die Vergleiche teilen dieselben Warnungen. Die Stichprobe ist klein und die Börsenmeldungen sind unvollständig. Die Häufung vor dem Signal belegt keine Vorhersage späterer Liquidationen.

## M15.38 · Abstand zwischen den Starttagen

[Abstände und Reihenfolge](gaps.csv) nach absoluten Kalendertagen. Die Warnung verändert das Netto bei 0 Tagen um −11,75 (47 Fälle), bei 1–7 Tagen um +135,13 (36), bei 8–30 Tagen um +101,51 (21) und darüber um −4,08 (8). Ohne 2025 verschwindet der gesamte Vorteil bei 1–7 Tagen. Der beobachtete Zusammenhang erlaubt keine kausale Zuordnung.

## M15.39 · Erneuter Short

[Einzelabrechnung](trades.csv). Nach dem bedingten Ausstieg wird frühestens drei Stunden später ein tieferes Open als drei Stunden zuvor gesucht. Einmaliger erneuter Einstieg am folgenden Open vor dem ursprünglichen Ablauf. Neue Gebühren und neues Risiko von 25 USDT je Einstieg vor Lücken. Insgesamt 13 zusätzliche Trades mit 325 USDT summiertem geplantem Risiko über die Zeit, zehn Stopps, −186,40 USDT zusätzlicher Nettobeitrag. Die Konten haben das gleiche Positionslimit, aber unterschiedlichen Risikoumsatz.

## M15.40 · Stabilität

[Jahresbeiträge](annual.csv) des bedingten Ausstiegs nach ursprünglichem Einstieg 2023 +30,29, 2024 +77,45, 2025 +509,75 und 2026 bis November +121,08. Die 45 Läufe umfassen je Regel auch den separaten Ausschluss jedes Jahres. Gesamtstress entfernt 2025, verdoppelt Kosten, belastet Stopps zusätzlich mit 50 Basispunkten und zieht die fünf besten positiven UTC-Ursprungswochen ohne Nachbelegung ab. Maximaler Rückgang auf Stundenbasis. Die geforderten positiven Stresswerte fehlen. 2027 bleibt gesperrt.

## Reproduktion

Python, NumPy und pandas. Eingaben aus M15.30 und M15.35 unverändert. Für die neuen Kontrollstunden fetch40.py mit jobs.csv in einem eigenen Ordner unter Python 3.11 mit pyarrow 19.0.1 und zstandard 0.23.0 ausführen und liq0.jsonl gegen archive.sha256 prüfen. Die historischen Archivdateien können sich ändern. Die folgenden Befehle laufen in scripts/m1540.

    python run40.py .. ../raw1510 ../raw1530 ../raw1535 ../raw1540
    python -m unittest discover
