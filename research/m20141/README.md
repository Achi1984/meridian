# M20.141–160 · Verluste vor dem Einstieg erkennen

**Keine neue Regel übernehmen.** Der Filter spart im frühen Fenster Geld, schließt später aber zu viele Gewinner aus. Die defensive Cashvariante verfehlt ebenfalls die [vorab festgelegten Anforderungen](https://github.com/Achi1984/meridian/issues/2955). Keine Parametersuche, keine Änderung am Betrieb. 2027 ist gesperrt.

## 141–145 · Welche Positionen hätte der Filter verhindert?

Für 322 ursprüngliche Longs außerhalb von ALGO messen wir die einstündige Rendite des Coins und von BTC. Die letzte verwendete Binance-Spotkerze endet 15 Minuten vor dem Einstieg. Der Filter sperrt nur bei negativer Rendite unter der BTC-Rendite. Fehlende Eingangswerte würden separat gesperrt. Alle Beobachtungen waren vollständig. Gewinner und Verlierer bestimmen wir erst danach aus den regulären Nettoausstiegen einschließlich Funding.

| Bei 14 Basispunkten je Seite | Verlustquote aller Trades | Verluste unter gesperrten Trades | Entgangene Gewinner | Vermiedene Verluste in USDT | Entgangene Gewinne in USDT |
|---|---:|---:|---:|---:|---:|
| Ausgangspaar früh | 86/147 | 37/60 | 23 | 303,11 | 229,73 |
| Ausgangspaar spät | 72/175 | 28/74 | 46 | 235,74 | 387,15 |
| Defensiv früh | 28/48 | 13/18 | 5 | 97,17 | 37,61 |
| Defensiv spät | 23/61 | 7/20 | 13 | 62,78 | 129,77 |

[Diagnose nach Einstiegsjahr und Kosten](diagnostics.csv). Bei unveränderten ursprünglichen Größen stammt der direkte Vorteil im frühen Ausgangspaar aus 2023 (+76,69 USDT). Im Jahr 2022 betrug er −3,31 USDT und in allen drei späteren Jahren war er ebenfalls negativ. Das defensive Portfolio ist eine Teilmenge. Keine Verdopplung der Stichprobe durch die zwei Kostenstufen.

## 146–150 · Warum war das frühe Fenster schwächer?

[Aufschlüsselung nach Jahr, Strategie und BTC-Phase](attribution146.md). Bei 14 Basispunkten glichen 2022 die ALGO-Einstiege mit +95,18 USDT die übrigen Longs mit −100,21 USDT fast aus. 2023 verloren beide Teile Geld. Über beide Jahre zusammen erzielte das Ausgangspaar brutto +17,47 USDT. Nach 153,68 USDT Ausführungskosten und 52,17 USDT Fundinggutschrift blieben −84,04 USDT. Die übrigen Longs waren bereits vor Kosten negativ. Unterschiedliche Börsen, Marktphasen und Fensterlängen erlauben keine eindeutige Ursachenzuordnung.

## 151–155 · Kapitalverteilung

Je 1.000 USDT Startkapital pro Fenster. Das Ausgangspaar und die defensive Auswahl entsprechen [M20.101](../m20101/README.md). Gesperrte Positionen rücken nicht nach. Freies Kapital bleibt unverzinst. Die separate Cashvariante verzichtet unter dem BTC-SMA200 des abgeschlossenen UTC-Vortags auf neue Nicht-ALGO-Longs der defensiven Auswahl. ALGO behält seine Regeln. Das kurzfristige Veto kommt in dieser Variante nicht zum Einsatz.

| Netto in USDT | Früh 7 bp | Früh 14 bp | Spät 7 bp | Spät 14 bp |
|---|---:|---:|---:|---:|
| Ausgangspaar | −8,25 | −84,04 | 1.115,72 | 975,10 |
| Mit Veto | 41,88 | −22,29 | 938,03 | 823,41 |
| Defensiv | 69,96 | 33,44 | 799,75 | 732,20 |
| Defensiv mit Veto | 126,94 | 99,15 | 724,73 | 663,74 |
| Defensiv mit Cash | 106,75 | 75,26 | 799,74 | 732,72 |

Früh umfasst 29.01.2022 bis 31.12.2023, spät 29.01.2024 bis 30.11.2026 UTC. Kosten je Seite. Tatsächliche Folgegrößen im Modell können sich durch veränderte Guthaben und Losrundung ändern. Im späteren Fenster entfallen durch die Cashregel nur drei der 61 defensiven Longs. Ihr Effekt liegt je Kostenstufe zwischen −0,0052 und +0,52 USDT.

## 156–160 · Gemeinsame Prüfung

[20 Simulationen](scores.csv) enthalten maximale Rückgänge einschließlich offener Positionen im 15-Minuten-Raster, direkten Effekt und Folgeeffekte. Die Spalte funding ist hier positiv bei Gutschriften. Im frühen Fenster fehlt ein Bewertungspunkt. Zwischenzeitliche Tiefs sind unbekannt. Für beide Stressrechnungen bleiben die Größen unverändert. Wir entfernen getrennt die fünf besten positiven UTC-ISO-Verkaufswochen oder die fünf besten positiven Einstiege. Zeitgleiche ALGO-Buchungen und Teilverkäufe desselben Einstiegs werden dafür zusammengefasst.

Jede neue Variante muss in allen vier Fällen ihre jeweilige Referenz übertreffen, unter 15 % Rückgang bleiben und sowohl regulär als auch nach beiden Abzügen positiv sein. Nur die Cashvariante besteht einen Einzelfall, spät bei 14 bp. Früh bleiben beide Stresswerte bei allen Modellen negativ. Beide Fenster sind Entwicklungsdaten. Ein unabhängiger Nachweis steht aus.

## Reproduktion

Python 3.11 im Modulordner. Absolute Pfade als Umgebungsvariablen setzen. OLD enthält die ursprünglichen M19-Module, DATA die historischen Archive, INPUT und BTC die input.json und btc.csv aus #2934, PREV die vier temporären fixed-Handelslisten aus #2949. Die Eingaben werden gegen Prüfsummen kontrolliert. Die beiden Referenzfunktionen prüfen die Berechnung auf denselben Daten.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```

[Claude #2956](https://github.com/Achi1984/meridian/actions/runs/52096689660) liefert die Vergleichsentscheidung für 322 unterschiedliche Einstiege. [Copilot #2958](https://github.com/Achi1984/meridian/pull/2958) prüft 430 zusammengefasste Einstiege bei zwei Kostenstufen. close141.py liest 1.288 Schlusskurse separat über die Zeitstempel der Börse und rechnet die Renditen mit Dezimalarithmetik nach. verify141.py prüft beide Stressrechnungen je Simulation erneut aus den Verkaufsbuchungen.
