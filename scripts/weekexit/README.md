# Ausstiege im Wochenverlauf

[Vorabplan #2316](https://github.com/Achi1984/meridian/issues/2316) · [Vorstudie #2315](https://github.com/Achi1984/meridian/pull/2315) · [Datenlauf](https://github.com/Achi1984/meridian/actions/runs/51394742411)

**Kein Wechsel der Ausstiegsregel.** Bei den ETH-Paaren bringt Halten bis Samstag in beiden Zeiträumen das höchste Netto. Teilverkäufe senken gegenüber Freitag den maximalen Rückgang in beiden Zeiträumen, verfehlen aber spät das Freitagsnetto um 0,33 USDT. Im frühen Block ist jeder kombinierte Stresstest negativ. Keine Variante besteht beide Blöcke.

## Historische Simulation

1.000 USDT je Variante und Zeitraum. Früher Block Dezember 2021 bis Dezember 2023, später Block Januar 2024 bis November 2026. Netto in USDT. DD ist der größte stündlich beobachtete Rückgang vom bisherigen Kontohoch. 2× verdoppelt Gebühren und Slippage. Ohne fünf entfernt je Kostenstufe die fünf besten Wochen des jeweiligen Laufs und berechnet das Konto mit angepassten Größen neu. Stress kombiniert beides. Die Blöcke sind getrennt und bereits erforscht. 2027 bleibt reserviert.

### Montagsregel früh · 28 Wochen

|Ausstieg|Netto|DD %|2×|Ohne fünf|Stress|
|---|---:|---:|---:|---:|---:|
|12 h|4,69|0,87|-3,90|-9,66|-16,44|
|24 h|-0,57|1,30|-9,13|-18,82|-25,25|
|48 h|-5,38|2,16|-13,95|-26,93|-33,55|
|72 h|8,98|2,86|0,33|-20,54|-27,31|
|96 h|14,78|2,38|6,08|-23,80|-30,29|
|120 h|5,42|2,64|-3,24|-35,26|-41,87|
|Warnsignale|-16,26|2,77|-30,15|-35,27|-47,18|
|Teilverkäufe|-2,92|2,37|-11,16|-29,45|-35,38|
|Einstand|-5,24|2,83|-18,49|-44,87|-55,77|
|Kombiniert|-14,72|2,55|-26,44|-32,05|-41,61|

### Montagsregel spät · 52 Wochen

|Ausstieg|Netto|DD %|2×|Ohne fünf|Stress|
|---|---:|---:|---:|---:|---:|
|12 h|25,75|0,63|15,60|8,86|0,18|
|24 h|28,58|1,73|18,35|7,35|-1,02|
|48 h|56,39|2,01|45,97|20,54|12,05|
|72 h|39,71|4,59|29,38|-8,62|-16,78|
|96 h|69,73|4,00|59,16|12,05|3,76|
|120 h|41,66|6,69|31,34|-25,06|-33,08|
|Warnsignale|-1,10|4,61|-14,03|-24,61|-35,61|
|Teilverkäufe|11,70|5,32|-2,78|-22,40|-34,39|
|Einstand|13,24|5,13|-1,92|-49,74|-62,49|
|Kombiniert|-10,33|4,69|-26,83|-29,69|-44,10|

### ETH-Paare früh · 48 Wochen

|Ausstieg|Netto|DD %|2×|Ohne fünf|Stress|
|---|---:|---:|---:|---:|---:|
|12 h|13,45|1,65|-4,24|-10,19|-25,54|
|24 h|17,79|1,33|0,03|-13,09|-27,59|
|48 h|20,03|2,00|2,19|-20,56|-35,14|
|72 h|29,29|3,64|11,27|-20,13|-34,86|
|96 h|23,72|3,74|5,79|-28,26|-43,18|
|120 h|53,87|3,12|35,40|-16,19|-31,81|
|Warnsignale|2,90|3,71|-15,83|-24,92|-42,19|
|Teilverkäufe|36,51|2,39|21,30|-0,35|-13,91|
|Einstand|20,07|3,79|2,05|-39,74|-54,81|
|Kombiniert|5,51|3,51|-10,00|-20,48|-34,78|

### ETH-Paare spät · 45 Wochen

|Ausstieg|Netto|DD %|2×|Ohne fünf|Stress|
|---|---:|---:|---:|---:|---:|
|12 h|8,09|1,80|-3,03|-7,95|-17,82|
|24 h|16,28|2,11|5,04|-5,16|-14,19|
|48 h|56,57|1,07|44,92|25,52|15,60|
|72 h|33,55|2,70|22,11|-10,20|-19,41|
|96 h|62,79|2,62|51,08|12,19|2,65|
|120 h|84,46|2,75|72,53|32,10|22,37|
|Warnsignale|29,79|2,95|29,12|11,15|9,66|
|Teilverkäufe|62,46|1,71|56,27|32,80|25,22|
|Einstand|42,96|1,75|33,56|3,95|-0,42|
|Kombiniert|33,18|1,33|34,76|15,21|16,73|

## Was zwischen Einstieg und Ausstieg passiert

Spät bei den ETH-Paaren erreicht der 120-Stunden-Lauf im Mittel 4,61 USDT zwischenzeitlichen Gewinn und gibt 2,74 USDT zurück. 17 Wochen drehen vom Plus ins Minus. Mit Teilverkäufen in 38 der 45 Wochen sinken diese Werte auf 2,84 und 1,45 USDT sowie acht Wechsel ins Minus. Der alleinige Einstandsausstieg schließt 21 von 24 ausgelösten Fällen mit Verlust. Das Signal reagiert erst bei null oder darunter und wird eine Stunde später ausgeführt. Hochpunkte sind im Nachhinein bekannte Beobachtungen. Die Medianstunde in profile.csv berücksichtigt nur positive Hochs.

## Verfahren und Grenzen

* Montag 00 UTC. Eingefrorene 96-h-Stichprobe aus #2315, einschließlich dortiger Ausfälle und möglicher Verzerrungen durch fehlende Kurse, Delistings und Spotdaten. Für 12 h entfällt dadurch spät gegenüber #2315 je Familie eine aktive Woche. Alle vier 96-h-Ergebnisse stimmen mit #2315 überein. Kein zusätzlicher Ausfall bis 120 h. Innerhalb einer Familie sind die Termine identisch, zwischen Familien unterscheiden sie sich.
* Referenz handelt schwache Altcoins short gegen ETH long bei steigender BTC-Dominanz, steigendem OI und nichtnegativem Funding. Die zweite Familie handelt laut sechs Stimmen aus #2315 in beide Richtungen gegen ETH. Pro Alt ein Sechstel des Minimums aus 1.000 USDT, 90 % Kapital und 1 % Kapital geteilt durch Distanz. ETH gleicht den Nettowert aus. Keine laufende Anpassung des Hedge.
* Binance USD-M. Pro Seite 5 Basispunkte Gebühr und 5 Slippage auf Umsatz, Funding nach Einstieg bis einschließlich Schließung auf Markwert, vor jeder Reduktion. Gemeinsame Margin mit Kontostopp bei Nettovermögen ≤5 % des offenen Bruttowerts, 1 % Zusatzkosten. Keine simulierte Liquidation. Stundenwerte können Spitzen innerhalb der Stunde übersehen. Keine Orderbuchtiefe, Ausführungsgarantie oder exakten Börsenstaffeln.
* Dynamische Regeln enden spätestens nach 120 h. Netto umfasst bereits realisierte Beträge und die hypothetische Schließung zum Markpreis nach Kosten. Ab +1 % des ursprünglichen Bruttonominals wird der Einstandsschutz aktiv und signalisiert bei Rückfall auf höchstens null. Teilverkäufe reduzieren bei +1 und +2 % um je ein ursprüngliches Drittel. Warnsignale schließen nach Erreichen von +1 % frühestens ab Stunde 12 bei mindestens drei Stimmen. Kombiniert hat der vollständige Ausstieg Vorrang. Ausführung jeweils zum nächsten Stundenbeginn.
* Stimmen sind sinkender Alt-Umsatz über sechs abgeschlossene Stunden gegen die sechs davor, fallendes nach Anfangsnominal gewichtetes Alt-OI über sechs Stunden mit 15 Minuten Abstand, aktuell zahlungspflichtiges Nettofunding laut letzten Sätzen sowie sinkendes Bruttoergebnis gegen vor sechs Stunden. Fehlendes OI enthält sich. Früh fehlen bei Referenz und Paaren 2/4.920 und 3/10.560 Alt-Stunden, spät 1/9.360 und 27/8.880.
* passed in results.csv verlangt pro Block mindestens 30 aktive Wochen, positives Netto über der eigenen 96-h-Regel, höchstens deren DD, positiven Stress und keine Liquidation. Die Referenz kann sich selbst nicht schlagen. Früh hat die Montagsregel nur 28 Wochen. Die Auswahl der stärksten Variante nach dem Vergleich ist explorativ.

## Reproduktion

prepare.py erhält das entpackte pressure-Verzeichnis aus 4454e9e6076e992affefb9858797d8990bb43eda mit erzeugter features.csv. Die archivierten Einstiege und vier Datenpakete genügen zur Wiederholung in scripts/weekexit mit Python 3.12 und NumPy 2.3.5. Der PR-Lauf veröffentlicht zusätzlich ledger.csv mit allen Wochenverläufen als Zusammenfassung pro Woche und Szenario.

```bash
for i in 0 1 2 3; do cat raw$i.?? | base64 -d >weekexit$i.gz; done
sha256sum -c inputs.sha256
python -m unittest discover -v
python study.py
python check.py
```
