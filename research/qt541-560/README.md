# QT541–560 · ALGO 120, BTC-Phase und gemeinsames Kapital

ALGO allein mit BTC-Filter bleibt ein Forschungskandidat. DOT bringt im geprüften Mix weniger Gewinn und einen geringeren beobachteten Rückgang. Keine Freigabe. Unter Kostenstress ist die Null im Mix vollständiger Verzicht auf Einsatz.

## Durchlaufende Konten 2022–2026

Netto in USDT bei 1.000 Start, nur Januar bis November. Basis verlangt positives BTC20, Filter zusätzlich BTC über dem 200-Tage-Mittel der Eröffnungen.

| Auswahl | Kelly | Aktive Gruppen | Rückgang | Kelly doppelte Kosten | Fix 25 % | Fix doppelte Kosten |
|---|---:|---:|---:|---:|---:|---:|
|Basis Mix|0,00|0 von 520|0,00 %|0,00|−85,71|−154,91|
|Filter ALGO|+35,84|62 von 255|3,31 %|+11,82|+110,39|+45,37|
|Filter DOT|−21,63|8 von 178|2,35 %|0,00|−51,98|−94,69|
|Filter Mix|+9,53|26 von 353|0,74 %|0,00|+28,71|−25,62|

Der Filter streicht ganz 2022. Auch ab 2023 steigt Kelly im Mix von +0,90 auf +9,53, bei ALGO von +12,67 auf +35,84. Das Ergebnis hängt vom Startzeitpunkt ab. Bei Jahresreset 2026 sinkt der Mix mit Filter von +19,00 auf +2,47. ALGO erreicht dann gefiltert nur 27 ausgeführte Gruppen und damit kein Kelly-Gewicht. Der konstante Einsatz ist eine Kontrolle mit anderer Risikoauslastung.

## Was 2022 schiefging

| ALGO je 1.000 Nominal | Direkt | Passiv anteilig | Adaptiv | Adaptiv doppelte Kosten |
|---|---:|---:|---:|---:|
|2022|−548,36|−440,54|−455,17|−531,35|
|2023|−164,19|−254,02|−136,28|−195,95|

2022 verlieren die 20 Direktsignale ab fünffachem Volumen 251,07 USDT und die übrigen 79 Termine passiv 204,10. November allein kostet 245,27. Auch ohne diesen Monat bleiben −209,90. Gefiltert ergibt ALGO 2023 bis 2026 je Jahr −98,27 / +207,09 / +90,09 / +263,81. Ohne die jeweils drei größten Gewinne bleiben −243,46 / −71,92 / −208,68 / +24,03. Die Abhängigkeit von Einzelgewinnen spricht für einen unveränderten Vorwärtstest.

Bei acht von 436 zusätzlichen Terminen weicht der erste aggregierte Abschluss von der Kerzeneröffnung ab. Diese Termine tragen bei einfachen Kosten +19,81 für ALGO und in Summe +9,25 für DOT bei. Das erklärt den Verlust 2022 nicht.

## Ablauf und Grenzen

QT541–545. Vorab #3704 auf #3697. BTC211–220 liefert die Kalender und zusätzlichen Preise. 289 zusätzliche Tagesarchive mit Prüfsummen von Binance USD-M für 436 Termine, dazu 331 aus QT540. Januar bis November je Jahr, Dezember bleibt ausgelassen. Nur Long bei positivem BTC20. Übernahme der unveränderten Signal- und Sperrzeiten. Unterschiedliche Eröffnungen in Minutenkerze und aggregierten Abschlüssen stehen in mismatch.csv. Die Modellpreise kommen wie zuvor aus Kerzen.

QT546–550. Einstieg eine Minute nach Signal. Direkt ab fünffachem Volumen im letzten abgeschlossenen 15-Minuten-Intervall gegenüber dem Median der vorigen 96. Sonst passive Kauforder 2 Basispunkte unter Eröffnung, abgerundet auf 0,00001 bei ALGO und 0,001 bei DOT. Anteil aus aggressiven Verkäufen strikt unter Limit in Sekunde 1 bis vor Sekunde 60, höchstens 1.000 USDT. Aktiver Ausstieg nach 120 Minuten. Aktiv 7 und passiv 2 Basispunkte je Seite, im Stress verdoppelt, Funding separat. Keine echte Warteschlange, Spread- oder Latenzmessung. Preise und Stückelung bleiben Annahmen.

QT551–555. years.csv vergleicht direkte, passive und adaptive Einstiege pro Jahr. details.csv trennt BTC-Phase und Volumenzweig. ex3 entfernt die drei größten positiven Beiträge je Zeile. full.csv enthält auch ungenutzte Termine. Die Summen bei 1.000 USDT je Termin sind keine Kontorenditen.

QT556–560. Überlappungen bilden eine Gruppe. Nicht ausgeführte Limits reservieren eine Minute, sonst 120. Paketgewinn geteilt durch 2.000 im Mix, 1.000 im Einzeltest. Aufteilung 50/50 ohne Umverteilung. Ab 30 strikt abgeschlossenen Gruppen mit Ausführungen wird Viertel-Kelly mit n/(n+30) gedämpft. Modellhistorie läuft auch bei Gewicht null weiter. Maximal 1.000 USDT Kapitalbasis, Teilquoten linear skaliert. Kontogewinn gegenüber 1.000 Start, Vergleich mit konstant 25 Prozent Investitionsquote. Rückgänge nur an Gruppenenden. Jahreszeilen starten jedes Mal neu. all und 23plus sind durchlaufende Simulationen ab 2022 bzw. 2023. 23plus ist eine nachträgliche Diagnose der Jahresabhängigkeit. Keine unabhängige Validierung und keine Einsatzfreigabe.

## Reproduktion ab Branchwurzel

Python 3.11+, pandas, Git, tar und curl. Erster Lauf lädt öffentliche Archive. Keine Zugangsdaten.

```sh
git fetch origin pull/3708/head
tmp=$(mktemp -d)
git archive 2c27f76009d83b80eb9890cb57867fd954cf0b47 research/btc171-180 research/btc211-220 | tar -x -C "$tmp"
cp -R research/qt541-560 research/qt521-540 research/qt481-500 research/qt461-480 research/qt441-460 research/qt161-180 "$tmp/research/"
cd "$tmp/research/qt541-560"
python study.py
python -m unittest
python audit.py
```

Optional mit kelly_ref.py aus Claude-Lauf 53191761277 im Python-Pfad über `python compare.py`.

Claude #3705 bestätigte alle 13.316 Gewichtsberechnungen einschließlich Wiederholungen und Nullgewichten. Zwei Durchläufe lieferten identische Ausführungs- und Ergebnisdateien.
