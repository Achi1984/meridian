# Montagsrotation und Absicherung

[Vorabplan #2312](https://github.com/Achi1984/meridian/issues/2312). Folgestudie auf denselben historischen Daten, 2027 unangetastet. Keine der 16 Varianten besteht beide Blöcke. Keine Aktivierung.

## 1.000 USDT Startkapital pro Variante und Block

ETH als Long-Hälfte gegen die gefilterten Altcoin-Shorts, unveränderte dynamische Größe. Netto und kombinierter Stress in USDT. Stress verdoppelt Gebühren und Slippage und entfernt die fünf besten Portfoliotage der jeweiligen Kostenstufe mit vollständiger Neuberechnung. Früh Dezember 2021 bis Dezember 2023, spät Januar 2024 bis November 2026.

|Uhrzeit|Früh netto|Spät netto|Spät max. DD|Früh Stress|Spät Stress|
|---|---:|---:|---:|---:|---:|
|So 18:00 New York|2,44|23,02|0,96 %|−16,62|−2,28|
|Mo 00:00 UTC|4,85|26,01|0,81 %|−16,37|0,53|
|Mo 09:00 Berlin|−2,83|0,85|2,26 %|−26,58|−23,46|
|Mo 09:30 New York|−5,81|−0,33|2,38 %|−25,62|−32,77|

Feste Uhrzeiten mit lokaler Sommerzeit, auch an Feiertagen. Die Fenster überlappen und messen keine kausale Wirkung einer Börseneröffnung. Die späte 00-UTC-Variante ist die einzige mit bestandenem Block. Am gleichen Termin reduzieren Stufen den späten DD auf 0,72 %, aber auch das Netto auf 21,51 und den Stress auf −1,60. Die dynamische Mischung erzielt 24,68 bei 0,96 % DD, kombiniert mit Stufen 19,84 bei 0,95 %. Keine Liquidation. Früh reichen schon die 29 Termine nicht für die 30er-Hürde, alle kombinierten Belastungstests sind dort negativ.

## Einordnung

* Die [Wochentagskontrolle #2311](https://github.com/Achi1984/meridian/blob/cce866b485c3136133876a0d81c34758f3d38aa2/scripts/dailyhedge/weekdays.csv) mit k=3 und Filtern zeigte früh montags +4,69 (28), donnerstags +8,11 (27), spät montags +28,32 (52), dienstags bis sonntags jeweils höchstens +0,71. Nur der späte Montag überstand den kombinierten Stress. Das war die Hypothesenquelle.
* Jetzt 257 geplante Montage. Gemeinsame Minutenabdeckung über alle Uhrzeiten für ausgewählte Ränge sowie BTC und ETH. 29/51 gehandelte Termine. 12.08.2024, 28.10.2024 und 21.09.2026 fehlen wegen Mark- oder Ausführungskursen. Gegenüber #2311 kommen 05.12.2022 und 27.04.2026 hinzu, da Lücken ungenutzter Coins hier nicht sperren. Die ersten beiden Ausfälle 2024 entfallen neu. Rückblickende Ausschlüsse können verzerren.
* Rotation ist ein Renditevergleich, kein gemessener Kapitalfluss. Freitag 00 bis Sonntag 00 UTC umfasst den Freitag und Samstag. ETH stärker als BTC geht beim ETH-Modell um 00 UTC früh mit +0,34 statt +0,05 USDT je Termin einher, spät mit +0,61 statt +0,43. Liegt der gleichgewichtete Durchschnitt der drei Alts vor ETH, sind die Mittel früh +0,02 statt +0,22 und spät +0,23 statt +0,59. Kleine Teilgruppen, kein zusätzlicher Filter. rotation.csv zeigt alle Zeitfenster.

## Regeln und Grenzen

Plan und Risikoindikatoren aus #2311 bis Samstag einschließlich, letztes Funding vor Sonntag. Schwächste drei Ränge nach Sieben-Tage-Rendite aus historischen Top 30. Pro Rang steigender BTC-Anteil, steigendes OI und Funding ≥0. Kein Ersatz. Nominal pro Paar ein Drittel des Minimums aus 1.000 USDT, 90 % Kapital und 1 % Kapital geteilt durch max(2 %, zweimal Streuung der halben täglichen ETH-minus-Alt-Renditedifferenz der sieben Tage). Jeweils halb Short, halb Long.

eth = bisherige ETH-Absicherung. tier = je Risikoflag aus #2311 ein Viertel weniger Nominal, mindestens null. Wegen des Fundingfilters kann negatives Funding hier kein weiteres Flag setzen. mix = BTC-Gewicht der Long-Hälfte als Varianz der Alt-minus-ETH-Tagesrendite geteilt durch die Summe beider Differenzvarianzen (bei zweimal null je 50 %). Dies ist eine inverse Varianzgewichtung ohne Kovarianzoptimierung. both = beide Änderungen. Keine Anpassung nach Einstieg.

Binance USD-M USDT Minuten-Opens, zwölf Stunden. Funding zum Markpreis (Start,Ende]. 5 bp Gebühren und 5 bp Slippage je Seite auf Umsatz. Cross-Margin-Modell, Kontostopp bei Markwert nach Schließkosten ≤5 % aktuellem Bruttonominal und 1 % Zusatzkosten. Keine Intraminuten-Extreme, historische Marginstaffeln oder garantierte Ausführung. 30 Handelstage, positives Netto und kombinierter Stress, keine Liquidation, maximaler Basis-DD höchstens wie eth 00 UTC, jeweils in beiden Blöcken erforderlich.

## Reproduktion

Python 3.12, numpy 2.3.5. Vier monday-Dateien aus [Lauf 51379267133](https://github.com/Achi1984/meridian/actions/runs/51379267133) oder dem separaten Archiv in scripts/monday ablegen. Die CI greift nur während der GitHub-Aufbewahrungsfrist von 90 Tagen auf den Lauf zu.

    cat signals.csv.?? > signals.csv
    sha256sum -c inputs.sha256
    python -m unittest discover
    python study.py
    python check.py

Zur Neuerstellung prepare.py mit dem Pfad zu den #2311-Eingaben (plan.csv, days0–7.csv, legs0–7.gz) starten. Für einen Neuabruf plan.csv hier ablegen und fetch.py mit Indizes 0 bis 3 ausführen. Neue Downloads können abweichen. check.py erfordert einen Git-Checkout des PR.
