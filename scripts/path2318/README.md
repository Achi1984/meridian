# Montagsstrategien mit Minutenkursen

[Vorabplan #2318](https://github.com/Achi1984/meridian/issues/2318) · [Vorstudie #2317](https://github.com/Achi1984/meridian/pull/2317) · [Rohdaten](https://github.com/Achi1984/meridian/actions/runs/51401045542)

**Keine Änderung am Betrieb.** In jedem der beiden Zeiträume verfehlen sämtliche Varianten die Kriterien. Das frühe Ergebnis ist nach doppelten Ausführungskosten und ohne die fünf besten Wochen durchgehend negativ. 2027 bleibt reserviert.

## Woher kommt der Unterschied bei 96 Stunden?

Bei den ETH-Paaren steigt das Netto in der ursprünglichen Stichprobe von 23,72 auf 62,79 USDT. In den BTC-Aufwärtsphasen gibt es in beiden Zeiträumen jeweils 18 aktive Wochen. Deren Ergebnis dreht von −6,73 auf +34,97 USDT. Seitwärts sinkt es von +10,45 auf +7,27, in Abwärtsphasen bleibt es mit +20,00 und +20,56 ähnlich. Das spricht für höhere Erträge innerhalb der Aufwärtsphasen. Die Beobachtung belegt keine Ursache und liefert keinen vorab bestätigten Einstiegsfilter.

Die Montagsregel steigt ursprünglich von +14,78 auf +69,73. Davon entfallen rechnerisch +25,29 auf mehr aktive Wochen (28 auf 52), +4,91 auf den Mix der Marktphasen und +24,75 auf veränderte Nettoerträge je aktiver Woche innerhalb der Phasen. Der jüngere Zeitraum ist auch länger. Eine aktive Woche ist ein Korb, unabhängig von der Anzahl einzelner Kontrakte.

[Zerlegung](effects.csv) nach Anzahl × Summe der mit Phasenanteilen gewichteten mittleren Wochengewinne. Jeder Faktor wird von früh auf spät ersetzt, sein Beitrag über alle sechs Reihenfolgen gemittelt. [Phasen](phases.csv) anhand BTCUSDT USD-M Eröffnung Sonntag 00 UTC gegen 30 Tage zuvor, über +5 % aufwärts, unter −5 % abwärts, sonst seitwärts. Die Komponente innerhalb der Phasen enthält auch Größen-, Kosten- und Auswahlunterschiede. Kleine Gruppen, keine unabhängige Bestätigung.

## Minutenstudie

Dezember 2021 bis Dezember 2023 und Januar 2024 bis November 2026 getrennt. 1.000 USDT Start pro Regel und Block. Von 173 Familienwochen bleiben 159. Jede Familie nutzt dieselben vollständigen 120-Stunden-Pfade für alle Ausstiege. Auch Minuten ohne gehandeltes Volumen und fehlende Markkurse sperren die Woche. [Ausfälle](coverage.csv) können das Bild erheblich verzerren. Beim jüngeren 96-h-Montagskorb fehlen 12.08.2024, 13.01. und 27.01.2025. Allein dadurch einschließlich erneuter Positionsgrößenrechnung steigt das Ergebnis von +69,73 auf +90,62. Es ist kein zusätzlicher Gewinn durch schnellere Ausführung.

Spät bei ETH-Paaren bringt täglicher Ausgleich +2,17 USDT gegenüber unverändertem Halten bis Samstag, früh −4,46. Teilverkäufe jede Minute geprüft verlieren spät 3,22 gegenüber stündlicher Prüfung. Bei Einstandsausstiegen sinkt die Zahl negativer Schließungen von 21 aus 23 auf 14 aus 27. Auch hier garantiert die Ausführung keinen Mindestpreis.

Netto und Stress in USDT. Maximaler Rückgang vom bisherigen Höchststand auf Minutenbasis. Stress verdoppelt Gebühren und Slippage und entfernt je Lauf die fünf höchsten Netto-Wochenergebnisse mit Neuberechnung der Größen. Bei dynamischen Regeln verschiebt die Kostenänderung auch Ausstiege. [Alle Kennzahlen](results.csv) einschließlich getrennter Tests, Brutto, Ausführungskosten und Funding (positiv gezahlt).

### Montagsregel · 25 und 49 Wochen

|Regel|Früh netto|DD %|Stress|Spät netto|DD %|Stress|
|---|---:|---:|---:|---:|---:|---:|
|48 h|-6,50|2,38|-34,04|65,15|2,03|20,82|
|96 h|6,00|2,51|-35,29|90,62|3,56|23,76|
|120 h|-2,41|3,55|-42,37|60,79|6,20|-14,94|
|Teile Stunde|-7,62|2,76|-38,08|29,60|4,03|-15,19|
|Einstand Stunde|-8,95|3,27|-50,33|29,68|4,74|-41,93|
|Teile Minute|-3,23|2,68|-37,68|23,14|4,03|-15,02|
|Einstand Minute|-4,08|2,76|-46,71|-0,20|4,47|-43,14|
|120 h + ETH-Ausgleich|-3,77|3,65|-43,12|63,46|6,11|-14,39|
|Teile Minute + ETH-Ausgleich|-3,65|2,67|-37,79|23,64|4,06|-14,92|

### ETH-Paare · 43 und 42 Wochen

|Regel|Früh netto|DD %|Stress|Spät netto|DD %|Stress|
|---|---:|---:|---:|---:|---:|---:|
|48 h|17,21|2,26|-36,35|58,52|1,33|18,32|
|96 h|23,87|3,70|-41,54|66,65|2,96|7,13|
|120 h|48,59|3,39|-35,17|85,59|3,08|24,27|
|Teile Stunde|29,68|2,63|-19,57|65,28|1,96|28,64|
|Einstand Stunde|27,59|3,82|-54,21|47,56|2,10|4,83|
|Teile Minute|33,25|2,64|-21,69|62,06|1,95|26,09|
|Einstand Minute|31,69|3,34|-57,54|49,70|1,85|9,86|
|120 h + ETH-Ausgleich|44,13|3,42|-38,08|87,76|3,01|24,72|
|Teile Minute + ETH-Ausgleich|29,97|2,71|-24,19|62,73|1,94|26,55|

## Regeln und Reproduktion

* Montag 00 UTC. Montagsregel short gegen ETH long, Paarstrategie in beide Richtungen gegen ETH. Einstiege aus #2317 bei 9f8d941e, frozen.csv ist entries.csv, prior.csv enthält die 96-h-Basiszeilen des alten Ledgers mit Block, Familie, Datum und Netto. btc.csv enthält die BTCUSDT-Eröffnungen aus den historischen USD-M Tagesarchiven der Top-30-Studie #2307.
* Je Altcoin ein Sechstel des Minimums aus 1.000 USDT, 90 % Kapital und 1 % Kapital geteilt durch Distanz. ETH neutralisiert den Nettowert zu Beginn. Dynamisch zusätzlich nach 24, 48, 72 und 96 Stunden auf den Markwert der verbliebenen Altpositionen ausgleichen. Ausführung eine Minute später. Bei gleichzeitiger Reduktion nur eine saldierte ETH-Order. Kein vollständiger Schutz vor Marktrisiko.
* Je ein Drittel des ursprünglichen Korbs bei +1 und +2 % des ursprünglichen Bruttonominals nach Kosten verkaufen oder separat nach Erreichen von +1 % bei Rückfall auf höchstens null schließen. Signal zum Markkurs und Ausführung zur nächsten Minuten- bzw. Stundeneröffnung. Ende nach spätestens 120 h. 5 bp Gebühren plus 5 bp Slippage je Seite auf Umsatz, Funding nach Einstieg bis einschließlich Schließung vor Umbau. Gemeinsame Margin, Kontostopp bei Nettovermögen ≤5 % des offenen Bruttowerts mit 1 % Zusatzkosten. Keine Liquidation beobachtet. Keine Tickdaten, echte Spreads, Orderbuchtiefe oder Börsenstaffeln.
* Je Block mindestens 30 aktive Wochen, positives und höheres Netto als eigene 96-h-Regel bei höchstens deren Drawdown, keine Liquidation, positiver Stress. Die Vergleichsregel selbst kann sich nicht übertreffen.
* In scripts/path2318 mit Python 3.12 und NumPy 2.3.5 die acht path-Dateien aus dem Datenlauf entpacken (90 Tage Aufbewahrung). Alternativ mit python collect.py je Nummer 0 bis 7 neu laden. Archivrevisionen und gzip-Zeitstempel können dabei die Dateihashes ändern. Die CI nutzt die Originalpakete und benötigt nach Ablauf eine neue Archivquelle.

```bash
export OPENBLAS_NUM_THREADS=1
python prepare.py
sha256sum -c inputs.sha256
python -m unittest discover -v
python study.py
python attribution.py
python check.py
```

## Gegenprüfung zu #942

Die fehlenden Wochen verändern den 96-h-Vergleich auch bei den anderen Gruppen. Vor und nach Einschränkung auf vollständige Minutenpfade ergibt sich folgendes Bild in USDT.

|Gruppe|Ursprünglich|Minutenstichprobe|Weggelassene Wochen im alten Lauf|
|---|---:|---:|---:|
|Montag früh|14,78|6,00|+8,83|
|Montag spät|69,73|90,62|−19,59|
|Paare früh|23,72|23,87|−0,05|
|Paare spät|62,79|66,65|−3,69|

Die Neuberechnung der Größen erklärt die verbleibenden Differenzen. Der Beitrag innerhalb der Marktphasen bei der Montagsregel steigt allein durch diese Auswahl von +24,75 auf +51,92. Der Minuten-Einstandsschutz verschlechtert die späte Montagsregel von +29,68 auf −0,20 USDT. 25 von 36 Ausstiegen schließen negativ gegenüber 23 von 29 bei Stundenprüfung.

Veränderung spät minus früh für die 96-h-Minutenstichprobe, jeweils in USDT. Kosten und gezahltes Funding werden vom Brutto abgezogen.

|Gruppe|Brutto|Gebühr und Slippage|Funding gezahlt|Netto|
|---|---:|---:|---:|---:|
|Montag|+85,61|+1,90|−0,91|+84,62|
|Paare|+38,69|−5,36|+1,26|+42,79|

Ein Teilverkauf genau um Mitternacht darf den ETH-Ausgleich eine Minute später nicht verdrängen. Der zusätzliche Grenztest scheiterte vor der Korrektur. Alle 596 historischen Kombinationen aus Teilverkauf und dynamischer Absicherung hatten bereits vier Ausgleiche. Der zweite Rechenweg (python audit.py nach study.py) verwendet dieselben aufbereiteten Kurse und Einstiege und bewertet den Bestand Minute für Minute.
