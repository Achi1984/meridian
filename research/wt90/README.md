# WT61–90 · Die beiden Kandidaten bestehen die ältere Gegenprobe nicht

**Entscheidung für die Forschung.** ALGO mit Fehlausbruch und SOL mit Kaskadenfolge nicht für einen neuen Paperbot empfehlen. Keine Optimierung auf diesen Daten. Bestehende Konten und M19.183 bleiben unverändert.

[Vorabplan](PLAN.md) · [Regeln und Daten](METHOD.md) · [Alle Zeiträume](results.csv) · [BTC-Phasen](btc.csv) · [ALGO-Referenzen](benchmark.csv) · [Prüflauf](https://github.com/Achi1984/meridian/actions/runs/53196504387)

## Januar 2022 bis einschließlich November 2025

Start mit jeweils 150 USDT. Durchgehende Simulation mit Funding, Gebühren und Slippage. Die Renditen beziehen sich auf den gesamten Zeitraum. Der Rückgang wird anhand geschlossener Positionen gemessen.

| Regel | Trades | Gewinne | Endstand | Rendite | Max. Rückgang | Doppelte Kosten | Ohne beste 3 Tage |
|---|---:|---:|---:|---:|---:|---:|---:|
| ALGO Fehlausbruch mit Marktfilter | 80 | 26 | 124,63 | −16,92 % | 20,42 % | 115,63 | 118,84 |
| SOL in Kaskadenrichtung | 261 | 105 | 139,10 | −7,27 % | 17,38 % | 109,00 | 123,59 |
| Gemeinsames Konto | 340 | 131 | 116,85 | −22,10 % | 30,65 % | 85,03 | 103,82 |

Das gemeinsame Konto sperrt parallele Positionen und erhöht das Stoprisiko pro Trade nicht. Trotzdem steigt der größte Rückgang. Die längste Verlustserie beträgt neun Abschlüsse, der höchste zusammenhängende Verlust 9,42 %. In den Einzelkonten waren es jeweils acht Verluste in Folge. Sowohl bei positiver als auch negativer BTC-24-Stunden-Rendite bleiben alle drei nachträglich getrennten Reihen unter 150. Die Auswertung zeigt keinen Grund, einen der beiden BTC-Zustände herauszufiltern.

| Separater Start zu Jahresbeginn | ALGO | SOL | Gemeinsam |
|---|---:|---:|---:|
| 2022 | 146,70 | 142,37 | 139,24 |
| 2023 | 145,35 | 151,66 | 148,58 |
| 2024 | 137,79 | 138,14 | 126,90 |
| Januar–November 2025 | 143,16 | 157,40 | 150,22 |

ALGO verliert in allen vier Abschnitten. SOL ist zweimal positiv. Ohne die drei besten Einstiegstage des jeweiligen Abschnitts bleibt auch dort kein Zeitraum im Plus. Die 261 SOL-Abschlüsse verteilen sich auf nur 46 UTC-Einstiegstage. Mehrere Trades am selben Tag sind keine unabhängigen Bestätigungen.

## Vergleich mit ALGO 120/240

Mit demselben nominalen Einsatz von zwei Dritteln des jeweiligen Guthabens enden die ungefilterten [Zeitreferenzen](bench.md) nach 768 und 665 Trades bei 44,42 bzw. 62,28 USDT. 2022 allein endeten sie bei 52,19 und 51,58. Sie haben keinen 1,5-Prozent-Stop. Diese Rechnung zeigt daher weder identisches Risiko noch die Performance bestehender Paperkonten. Der bessere relative Wert der ALGO-Rückkehr reicht für sich nicht für eine Freigabe. Die Kontrollperiode aus #3524 stimmt bei voller Größe für beide Haltedauern in Tradezahl, Gewinnen und beiden Kostenrechnungen mit den historischen Sollwerten überein.

## Daten und Prüfpfad

Je 137.472 Viertelstunden einschließlich Vorlauf auf Binance USD-M für BTC, ALGO und SOL. Von 1.126 ALGO-Rückkehrsignalen haben 1.122 beide OI-Messpunkte. Elf nicht verwertbare OI-Tagesarchive wurden ausgeschlossen. 32.997 direkte SOL-Liquidationsmeldungen an 47 Monatsersten. Keine tägliche Vollabdeckung. 4.296 ALGO- und 4.371 SOL-Fundingtermine ohne erkannte Lücke.

Der erste Abruf stoppte wegen fehlender SOL-Monatskerzen. Für 26.–28. Februar und 1.–2. April 2022 wurden insgesamt 480 SOL-Kerzen aus geprüften Tagesarchiven eingesetzt. Der zweite Lauf stoppte an einem Nullumsatzbalken. Im dritten Lauf wurden zwölf flache BTC- und jeweils sieben flache ALGO- und SOL-Balken nur als Referenz akzeptiert. Eine SOL-Position und dieselbe Position im gemeinsamen Konto wurden nicht abgerechnet. Der Datenfehler im ersten Lauf und die Anpassung der Datenprüfung änderten keine Handelsschwelle.

Der erfolgreiche GitHub-Lauf verwendete f765d2074b4c0bdcbb48a9b7befd820f7ae6d926. Die Prüfsumme der exportierten Abschlüsse in replay.json ist a56e6d259d2188495891a4628984054944423d046cc99c6cf4b292a85c730481 (SHA-256). check_tape.py berechnet aus Preisen und Funding die drei Konten erneut, einschließlich Rückgang, Kostenstress und Auslassung der besten drei Tage. Die gemeinsame Reihe enthält Überschneidungen mit den Einzelreihen.

## Externe Referenzfunktionen

[Claude #3744](https://github.com/Achi1984/meridian/blob/256de520ebfb70612a439470e5d074cd00ac1344/research/wt90-claude/net_ref.py) lieferte net_ref.py. Dessen Standardwert bedeutet 1 % Nominal. Für die festgelegten 1 % Stoprisiko setzt audit.py den Parameter nominal explizit auf 0,01 / 0,015. Alle 681 Abrechnungen einschließlich der wiederholten Portfolioabschlüsse stimmen in beiden Kostenmodellen innerhalb einer absoluten Toleranz von 10⁻¹² überein. [Copilot #3746](https://github.com/Achi1984/meridian/blob/2d98afd5b98b2344d8de8c2fea4b1d3162672fd0/research/wt90-copilot/streak_ref.py) bestätigte beide Verlustserienkennzahlen in allen drei Konten und 65.536 synthetischen Folgen. Elf lokale Tests bestanden. Diese Prüfungen kontrollieren die Berechnung, nicht die künftige Profitabilität.
