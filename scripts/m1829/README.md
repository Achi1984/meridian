# M18.29 · Relative Schwäche bei Markterholung

**Entscheidung — keine Übernahme in den Paper-Test.** Die schwachen Coins brachten als Shorts im Tagesmittel kleine Gewinne. An denselben Tagen waren sie im Mittel schlechter als die übrigen Kandidaten. Der höhere Gesamtgewinn der Rangregel im ersten Zeitraum wiederholte sich im zweiten nicht. Keiner der 106 Tests bestand die Holm-Korrektur bei 5 %.

[Vorab festgelegt in #2594](https://github.com/Achi1984/meridian/issues/2594) auf #2593. Nur historische Forschung, keine Optimierung. 2027 bleibt gesperrt. Die bereits untersuchten Jahre sind keine unberührte Stichprobe.

## Was die drei Plätze verändern

Je Zeitraum ein simuliertes Konto mit 1.000 USDT, drei Plätzen, M18.25-Minutenpfaden, unverändertem Risiko, Stopps, Teilgewinnen und Funding. Netto in USDT bei einfachen Kosten. Nur bei 24h-Erholung ändert sich die Reihenfolge. Alle Signale bleiben zugelassen. Beiträge nach Einstiegstag enthalten auch die stärkeren Vergleichscoins.

|Vergabe|2021–23 gesamt|davon Erholung|2024–26 gesamt|davon Erholung|
|---|---:|---:|---:|---:|
|Alphabet|65,12|33,40|295,93|96,98|
|Umsatz|65,84|30,51|162,17|22,56|
|Zufall, Mittel aus 10.000|51,66|28,73|192,64|22,19|
|Schwächste zuerst|76,03|54,91|154,59|−17,33|

80,17 % bzw. 23,80 % der Zufallskonten lagen unter der Schwächerangfolge. Das ist kein Signifikanztest. Bei Zufall an allen Tagen betrug der Mittelwert 65,95 bzw. 289,78 USDT.

**Warum 141,34 USDT im zweiten Zeitraum fehlen** — An Erholungstagen verdrängte die Rangfolge 121 alphabetisch ausgewählte Trades mit 133,64 USDT Gewinn. 126 neue Trades brachten 8,75 USDT. Veränderte Größen gemeinsamer Trades trugen 10,58 USDT bei. Weitere 27,03 USDT fehlten an anderen Tagen durch Folgewirkungen im Konto. Die 216 Erholungstrades der neuen Reihenfolge ergaben 9,47 USDT bei ausbleibender Erholung, −12,36 bei schwacher Gegenbewegung, 24,91 bei erneutem Druck und −39,35 in der Vergleichsgruppe. Das Ergebnis des gesamten Kontos ist daher kein Maß für die isolierte Signalqualität.

## Ohne Platzlimit

15.278 historische Ereignisse, davon 7.381 mit positivem ETH/BTC-Führungssignal Z des eingefrorenen M18.23-Shorts nach mindestens 20 % Verlust in 30 Tagen. Z misst die Verbesserung der ETH- gegenüber der BTC-Rendite über zwei aufeinanderfolgende 24h-Fenster. Hauptanalyse mit Z > 0. Netto pro Einheit Stopprisiko R einschließlich Gebühren, zuerst Mittel innerhalb des Tages, dann über Tage. Jede Zeile verwendet ihre verfügbaren Tage.

|Schwäche|2021–23 R (Tage)|2024–26 R (Tage)|
|---|---:|---:|
|1 h|−0,024 (18)|+1,095 (3)|
|4 h|+0,215 (28)|+0,126 (12)|
|12 h|−0,008 (57)|+0,064 (33)|
|24 h|+0,050 (88)|+0,050 (154)|
|72 h|+0,047 (71)|+0,164 (144)|
|24 h ohne Erholung des Coins|−0,016 (45)|+0,019 (107)|
|24 h schwache Gegenbewegung|+0,037 (65)|+0,096 (115)|
|24 h erneuter Verkaufsdruck|−0,223 (14)|+0,114 (62)|

Bei gleichem Gewicht je Einzelsignal statt je Tag ergaben 400 bzw. 868 schwache 24h-Signale −0,117 bzw. +0,105 R. Ohne Z-Vorgabe ergaben 522 bzw. 1.149 schwache Signale im Tagesmittel +0,053 bzw. +0,062 R.

**Gleicher Einstiegstag** — Auf den 73 bzw. 129 Tagen mit beiden Gruppen betrug der Abstand schwach minus übrige −0,004 bzw. −0,087 R. Unkorrigierte zweiseitige p-Werte 0,951 und 0,053. Einzelne Definitionen von Schwäche ergeben folgende gepaarte Differenzen.

|24h-Vergleich|2021–23 R|2024–26 R|
|---|---:|---:|
|BTC|+0,013|−0,046|
|ETH|−0,029|−0,039|
|Altcoin-Markt|−0,016|−0,102|
|Korrelierte Coins|+0,010|+0,005|

BTC, ETH und Markt sind je Tag für alle gleich. Nur die Vergleichsgruppe kann die Reihenfolge gegenüber der eigenen Coin-Rendite verändern. Der erste Platz wechselte an 16 von 234 Tagen mit konkurrierenden Signalen. Bei 72 h wechselte die gepaarte Differenz von −0,028 auf +0,105 R. Der späte Rohwert p = 0,035 übersteht die Korrektur nicht. Kein Wechsel des Zeitfensters.

## Belastbarkeit der Schwächerangfolge

|Kontogröße oder Stressfall|2021–23|2024–26|
|---|---:|---:|
|Trades|274|589|
|Maximaler Drawdown|4,93 %|9,00 %|
|Ohne fünf beste positive Wochen, USDT|−42,89|−8,46|
|Ohne zehn beste Trades|−15,97|28,31|
|Ohne beide, Überschneidungen einmal entfernt|−68,56|−50,52|
|Doppelte Kosten|31,22|61,11|
|Dreifache Kosten|−10,17|−6,55|
|Doppelte Kosten ohne beide|−104,00|−137,55|
|Zusätzlich 15 Minuten Verzögerung|−112,56|−124,39|
|Ohne stärksten Coin|49,14|132,82|
|Ohne stärksten Monat|45,86|99,75|

Jahresbeiträge in USDT nach Einstieg für 2021 bis 2026 der Reihe nach +8,77 / +61,62 / +5,63 / +91,58 / +128,93 / −65,93. Erster Block 01.12.2021 bis 25.12.2023, zweiter 01.01.2024 bis 24.11.2026. Randjahre unvollständig.

|Aufteilung desselben Kontos, USDT|2021–23|2024–26|
|---|---:|---:|
|BTC Bulle|−14,99|117,64|
|BTC Bär|58,79|49,87|
|BTC seitwärts|32,22|−12,91|
|Rang 31–50|14,08|−23,68|
|51–100|7,50|32,05|
|101–150|41,90|8,36|
|151–200|12,55|137,85|

## Daten und Grenzen

Stichtag T um 00 UTC am Vortag. Erholung bedeutet, dass der Anteil positiver 24h-Renditen von unter 50 % bei T−h auf mindestens 50 % bei T steigt. Der Schwächewert mittelt die vier einfachen Renditedifferenzen im Fenster h. Negativ bedeutet schwach. Negative Rendite nach positiver Vorperiode zählt als erneuter Verkaufsdruck, sonst nichtpositive Rendite als ausbleibende Erholung, positive als schwache Gegenbewegung. Kleinster 24h-Wert zuerst, Gleichstand alphabetisch. Umsatz nach historischem Rang D−8 bis D−2. Historischer Korb einschließlich später endender Reihen. Zehn andere positiv korrelierte Nachbarn aus 60 Tagesrenditen bis T−72h mit mindestens 30 gemeinsamen Werten.

Bei schwachen 24h-Signalen lag die mittlere Breite bei 80,1 bzw. 78,1 %. Der Median der Umsatzänderung betrug −16,49 bzw. −17,00 %, Funding +1,98 bzw. +1,38 Basispunkte. Korrelationen mit Netto-R waren für Breitenbeschleunigung −0,077 / +0,174, Umsatzänderung −0,032 / +0,046, Funding +0,118 / −0,002 und OI-Änderung −0,042 / +0,077. Rein beschreibend. OI nur für 162/400 und 342/868 verfügbar. BTC/ETH-Liquidationen nur an einem bzw. vier Tagen, keine Aussage zum einzelnen Coin. Bei 1/4/12 h waren die zehn Vergleichsreihen 2025 nur bei rund 7 %, 2026 bei rund 4 % der Z-Signale vollständig. 24/72 h vollständig. Fehlende Werte bleiben unbekannt.

Grenzen der M18.25-Basis bleiben bestehen, darunter 1.290 fehlende Betas, 60 frühe Reihenenden mit Ersatzausstieg und 62 unsichere Fundingintervalle. Zeitstempel belegen keine tatsächliche Zustellung. Reale Ausführungen und Marktimpact sind unbestätigt.

## Nachprüfung

144 deterministische Kontopfade mit 0/1/5/15 Minuten Verzögerung, drei Kostenstufen und zwei Signalbasen. 120.000 Zufallskonten ohne zusätzliche Verzögerung, 10.000 je Kombination aus Zeitraum, Kosten und Signalbasis bei zufälliger Vergabe an Erholungstagen. 100.000 zirkuläre Block-Bootstraps mit vier UTC-Wochen einschließlich Leerwochen, zentriert und zweiseitig. Bei weniger als zehn aktiven Tagen bzw. Wochen oder unzureichenden Ziehungen p = 1. Je Zeitraum 45 Tages- und acht Wochenvergleiche. Holm über 106 neue und zusätzlich 709 bisherige einschließlich neuer Tests.

[Claude #2596](https://github.com/Achi1984/meridian/pull/2596) lieferte eine unabhängige Rechenreferenz. 15 Tests bestanden. Lokaler Abgleich der Klassifikation bei vollständigen Eingaben, 8.230 Erholungswerte, 1.467 Tagesreihenfolgen und beider Holm-Korrekturen bestanden. Keine unabhängige Reproduktion der Datenbeschaffung oder des Kontos.

- [Markt](../feat29/coverage.md), [Vergleichsgruppen](../peers29/method.md), [Kontext](../context29/coverage.md)
- [Alle Signale](all_signals.csv), [unbegrenzte Auswertung](unlimited.csv), [Gruppen](unlimited_groups.csv), [Kontextwerte](context.csv)
- [Konten](performance.csv), [Vergaben](comparison.csv), [Verdrängung](bridge.csv), [Zufall](random.csv), [Stress](stress.csv), [Tests](tests.csv)

b = 0/1 für frühen/späten Block, how = 0/1/2 für Alphabet/Umsatz/Schwäche, rule = 0/1 für alle/Z positiv. Die Skripte benötigen das lokale historische Archiv und die Zwischendaten der Vorstudien mit lokalem Verzeichnisnamen audited25 für m1825. Keine Rohdaten oder Zugangsdaten im Entwurf.
