# M15.51–55 · Zwei Einstiegstage im selben Konto

**Entscheidung vom 24.12.2026** · Keine neue Freigabe. Die vorab als Zusatzvergleich definierte Kombination aus gefiltertem Tag 7 und unverändertem Tag 30 bleibt im Gesamtstress knapp positiv. Die Hauptvergleiche haben keine positive Intervalluntergrenze. Auch der gemeinsame Börsenausschnitt bestätigt die Stabilität nicht. Alle Auswertungen enden spätestens im November 2026. 2027 bleibt reserviert.

[Vorabplan #2495](https://github.com/Achi1984/meridian/issues/2495) · [Claude #2496](https://github.com/Achi1984/meridian/issues/2496) · [Archivlauf](https://github.com/Achi1984/meridian/actions/runs/51676000275) · [126 Kontoläufe](runs.csv) · [Übersicht](summary.csv)

## M15.51 · Relativer Umsatz

Short am siebten UTC-Tag nach dem ersten archivierten Binance-Handelstag, wenn der USDT-Umsatz an Tag 5 mindestens dem Median aus Tag 1 bis 4 entspricht. Tag 6 bleibt als Puffer frei. Fehlende oder nicht positive Werte sperren den Einstieg. Claude und die NumPy-Rechnung stimmen bei allen 507 Entscheidungen überein. [Volumendaten](volume.csv).

125 von 507 Signalen erfüllen die Bedingung, 124 erhalten einen Platz. Der maximale Rückgang sinkt von 9,64 % auf 4,23 %, der Nettogewinn von 2.051,75 auf 1.233,38 USDT. Der Einsatz sinkt ebenfalls stark. Die Nettodifferenz pro Woche beträgt −3,12 USDT, korrigiertes Intervall −10,39 bis +3,27.

## M15.52 · Gemeinsame Plätze

| Regel | Trades | Netto | Max. Rückgang | 2× Kosten | Ohne 2025 | Ohne Top 5 | Gesamtstress |
|---|---:|---:|---:|---:|---:|---:|---:|
| D7 |468|2.051,75|9,64 %|1.903,17|415,05|626,24|−744,25|
| D7 gefiltert |124|1.233,38|4,23 %|1.159,59|416,06|164,52|−50,06|
| D30 |463|1.470,64|10,79 %|1.377,78|685,07|388,53|−252,17|
| D7 + D30 |783|2.602,36|13,07 %|2.409,16|1.067,10|1.207,04|−383,84|
| D7 gefiltert + D30 |550|2.415,84|9,41 %|2.257,89|1.206,64|1.138,75|+47,29|

Das [gemeinsame Konto](ledger_mix.csv) handelt 415 D7- und 368 D30-Signale. 231 entfallen. Gegenüber D30 allein +4,32 USDT pro Woche, korrigiertes Intervall −2,42 bis +11,51. Im [gefilterten Konto](ledger_mix_filter.csv) entfallen 82 Signale. D7 trägt 905,60 aus 111 Trades bei, D30 1.510,24 aus 439 Trades. Die Summe der Einstiegsnominale beträgt 137.500 gegenüber 195.750 USDT ungefiltert. Das maximale offene Stopprisiko ist vor Kurslücken identisch, die Gesamtexposition über die Zeit unterscheidet sich.

[Beiträge](contributions.csv) · [Nicht ausgeführte Signale](skipped.csv) · [Jahre](years.csv) · [Intervalle](comparisons.csv). 2025 trägt 1.209,20 zum gefilterten Konto bei. 2026 bis November sind es lediglich 16,35. Die Auswahl der 507 vollständigen Reihen aus M15.47 berücksichtigt rückblickend Datenverfügbarkeit bis mindestens D90. Das kann Ergebnisse verzerren.

**Wie stabil sind +47,29?** Ohne 2025, mit doppelten Kosten und zusätzlichem Stoppaufschlag bleiben 904,31 USDT. Die fünf besten positiven Einstiegswochen tragen 857,01 bei. Der Rest aus ungerundeten Werten entspricht rund 0,95 % des Startkapitals. Entfernt man zur Einordnung auch die sechste Woche (+124,89), bleiben −77,59. Diese Zusatzrechnung ist kein vorab festgelegtes Kriterium. [Stresswochen](stress_weeks.csv) · [314 Trades](stress_trades.csv).

## M15.53 und M15.54 · Haltedauer und früher Stopp

Alle 1.014 Termine besitzen die erforderlichen erweiterten Kurs- und Fundingdaten. [Abdeckung](coverage.csv). Ungefiltertes Portfolio bei 24, 48, 72, 120 und 168 Stunden mit jeweils neuer Platzvergabe.

| Stunden | Trades | Netto | Max. Rückgang | Gesamtstress |
|---|---:|---:|---:|---:|
|24|998|1.085,20|9,93 %|−772,68|
|48|950|1.675,37|10,00 %|−498,36|
|72|882|1.619,04|10,87 %|−861,21|
|120|783|2.602,36|13,07 %|−383,84|
|168|709|2.426,38|14,11 %|−623,75|

Bei 120 Stunden und 5 % statt 10 % Nettostopp für die ersten sechs Stunden sinkt das Netto auf 2.272,35, der Rückgang steigt auf 14,35 %. Die Zahl der Stopps steigt von 387 auf 438. Durch frühere Freigabe der Plätze ändern sich auch die folgenden Einstiege.

## M15.55 · Paarvergleich und Grenzen

70 Kontrakte mit gleichem archiviertem Starttag, je 63 gültige Termine an Tag 7 und 30, insgesamt 65 verschiedene Coins. Pro Termin erfüllen beide Börsen die Datenanforderungen. Binance-Volumenfilter auf beiden Märkten. Am OKX-Einstieg wird das historische Geldbuch innerhalb von 60 Sekunden für 250 USDT ausgewertet. Für das Funding dient dort der letzte Minutenkurs als Näherung. Die Marktdaten betreffen dieselben Zeiträume und Coins.

| Konto | Binance netto | OKX netto | Binance Stress | OKX Stress |
|---|---:|---:|---:|---:|
| Ungefiltert, 126 Trades |1.219,72|1.231,63|−386,66|−380,87|
| Gefiltert, 78 Trades |659,11|668,14|−302,94|−296,60|

Das ähnliche Ergebnis auf beiden Börsen stützt die Vergleichbarkeit der Simulation. Der positive Stresswert aus dem breiten Universum wiederholt sich auf keinem der zwei kleineren Konten. Es fehlt eine unabhängige Bestätigung.

## Methode und Nachbau

Je Konto 5.000 USDT, vier Plätze zu 250, ein Platz pro Symbol, bei Gleichstand nach Umsatz D−6 bis D−2 absteigend und Symbol. Kein Kursvorfilter. Stündliche Bewertung, regulär 120 Stunden oder 10 % Nettostopp inklusive Funding und Kosten. Lücken können das Limit überschreiten. 7 Basispunkte je Seite inklusive modellierter Slippage. Gesamtstress ohne Einstiege 2025, 14 Basispunkte je Seite plus 50 Basispunkte auf Stoppkäufe. Anschließend fünf beste positive UTC-Einstiegswochen ab Montag ohne Nachbelegung entfernen. Gepaarte zirkuläre Vierwochenblöcke inklusive Leerwochen, 5.000 Ziehungen, Seed 1520. 97,5 % pro Hauptfrage nach Bonferroni, übrige Vergleiche explorativ 95 %.

Mit Python, NumPy und pandas. Getrenntes Archivverzeichnis mit jobs.csv und fetch55.py. Indizes 0 bis 7 einmal ausführen und bundle-Dateien gegen archive.sha256 prüfen. Die übrigen Daten stammen aus M15.50 und M15.10. Aus scripts/m1555 ausführen.

    python run55.py .. ../raw85 ../raw90 ../raw1550 ../raw1555 ../raw1510
    python -m unittest discover
