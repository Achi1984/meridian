# M15.61–65 · Welche Short-Einstiege tragen das Ergebnis?

24.12.2026 · [Vorabplan #2501](https://github.com/Achi1984/meridian/issues/2501) · [Claude #2502](https://github.com/Achi1984/meridian/issues/2502) · [66 Läufe](runs.csv) · [Vergleiche](summary.csv) · [Jahre](annual.csv)

**M15.65 · Kein neuer Vorwärtstest.** Beide Hauptkandidaten verlieren im kombinierten Stress. Die geschützte Mischung M15.57 bleibt Vergleichsmaßstab. Auch sie verliert nach Entfernung der besten 5 % der Trades. Keine Betriebsänderung. 2027 bleibt reserviert.

| Short-Regel | Trades | Netto USDT | Max. Rückgang | 2026 anteilig | Ohne Top 20 | Stress |
|---|---:|---:|---:|---:|---:|---:|
| M15.57 Mischung |554|2736,59|7,91 %|−0,11|494,15|41,86|
| M15.61 Phase |497|2162,36|7,48 %|26,67|160,78|−108,44|
| D30 allein |463|1470,64|10,79 %|86,66|−389,90|−252,17|
| M15.62 D30 geschützt |466|1776,88|9,94 %|70,19|−161,16|−254,23|
| M15.63 Funding |431|2305,15|7,74 %|−78,71|22,51|−46,56|

## M15.61 · Tag 7 nur bei seitwärts laufendem BTC

Tag 7 erfordert wie zuvor Umsatz Tag 5 mindestens Median Tag 1–4. Zusätzlich darf BTC vom Open D−31 bis D−1 höchstens 5 % in beide Richtungen laufen. Tag 30 bleibt enthalten. Die 1.014 Auswahlentscheidungen stimmen mit der Claude-Funktion überein. 49 von 125 Tag-7-Signalen bleiben vor Platzvergabe. Der Vorteil im Teiljahr 2026 kostet über die Historie 574,23 USDT gegenüber der Mischung. Gepaarte wöchentliche Differenz −2,19 USDT, 97,5-%-Intervall −5,13 bis +0,38. [Entscheidungen](decisions.csv)

## M15.62 · Schutz isoliert

13 Warnungsausstiege, +306,24 USDT gegenüber D30 allein. Pro Woche +1,17 mit 97,5-%-Intervall +0,03 bis +2,80. Allein 2025 bringt +312,25. Ohne dieses Jahr bleibt eine Differenz von −6,01. Auf 90 gemeinsamen Terminen steigt das Netto bei OKX von 13,22 auf 287,16 und bei Binance von −2,86 auf 321,49 USDT. Beide Stressreste sind negativ. Gleiche Termine und Binance-OI verhindern eine unabhängige Bestätigung.

Die Ausstiegsstunden stammen aus M15.60. Abweichender vor Einstieg bekannter OKX-Start, Preisanstieg mindestens 5 % in drei Stunden, fallendes OI mit 15 Minuten Puffer und letztes abgerechnetes Funding ≤ 0. Ausstieg Folgeopen mit Stoppvorrang. Eigene Preise und Funding je Börse.

## M15.63 · Funding

Nichtnegative Summe der abgerechneten Raten in den 24 Stunden vor Einstieg, ohne Einstiegszeitpunkt. 471 von 632 möglichen Einstiegen bestehen. Bei NEWTUSDT am 19.07.2025 wechselt der Takt bei −8 Stunden von einer auf vier Stunden. Von −9 bis −8 gilt noch der alte Abstand. Die Prüfung des Taktwechsels verändert keine Kontowerte. Der Filter reduziert den Nettogewinn um 431,43 USDT.

## M15.64 · Die größten Gewinner

Für einen vergleichbaren Anteil entfernen wir die besten 5 % der Trades, aufgerundet und nur positive Ergebnisse. Keine Nachrücker. Bezugsgröße der Anteile ist die Summe positiver Nettoeinzelgewinne vor Verrechnung mit Verlusten.

| Regel | Trades | Netto USDT | Anteil Top 5 % | Rest USDT |
|---|---:|---:|---:|---:|
| Mischung |554|2736,59|30,57 %|−88,06|
| Phase |497|2162,36|29,72 %|−182,62|
| D30 geschützt |466|1776,88|30,73 %|−422,58|
| D30 Momentum |467|568,24|40,64 %|−2221,25|
| D30 Ausbruch |105|1026,14|45,64 %|−45,32|

Die Mischung ist weniger konzentriert als diese zwei Trendregeln. Der negative Rest zeigt trotzdem eine Abhängigkeit von großen Gewinnen. Die Benchmarks sind ereignisbezogene Long/Short-Varianten am Tag 30. Momentum folgt der Richtung über 20 Tage bis D−1, Ausbruch verlangt ein neues Hoch oder Tief des Opens gegenüber den 20 vorherigen Opens. Unterschiedliche Handelszahlen und Marktexposition begrenzen den Vergleich.

## Prüfbasis

Wie M15.60, 507 Kontrakte mit Historie bis Tag 90, mögliche Überlebensverzerrung. Historie bis November 2026, letzter Einstieg am 10. September. Das Teiljahr wurde bereits zur Hypothesenbildung verwendet. Keine Optimierung der Schwellen. Intervalle berücksichtigen die zwei Hauptfragen, frühere Forschungsrunden bleiben eine Einschränkung.

5.000 USDT, vier Plätze à 250, Priorität nach Vorumsatz, 120 Stunden oder 10 % Nettostopp, 7 Basispunkte je Seite. Stress mit 14 Basispunkten, 50 zusätzlichen Basispunkten bei Stopps, ohne Einstiege 2025 und anschließend ohne die fünf besten positiven UTC-Einstiegswochen. 5.000 gepaarte zirkuläre Vierwochenblöcke einschließlich Leerwochen, Seed 1520. Freigabe erfordert positiven Stressrest, positiven Rest ohne 20 Gewinner, maximalen Rückgang unter 20 %, positive Intervalluntergrenze und unabhängige Evidenz.

Aus scripts/m1565 mit NumPy, pandas, den M15.60-Archiven und der eingefrorenen eligibility.csv in scripts/m1560 ausführen.

    python run65.py .. ../raw85 ../raw90 ../raw1550 ../raw1510
    python -m unittest discover
