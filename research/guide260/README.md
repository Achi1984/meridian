# Guide260 · Kontrollregeln, Warnfenster und gemeinsames Kapital

**Keine Aktivierung.** Der BTC-Filter schlägt die einfache Halbierung in beiden historischen Panels. Sein Vorteil gegenüber der zeitlich angepassten Kontrollgruppe wechselt das Vorzeichen. Die wenigen Liquidationswarnungen rechtfertigen keine Sperre. Das getestete Viertel-Kelly konnte 2025 die Verluste begrenzen und fiel 2024 sowie 2026 hinter die feste Größe zurück.

[Plan vor Auswertung](PLAN.md) · [Ergebnisse einschließlich Beiträgen](Ergebnisse.md) · [Archivlauf](https://github.com/Achi1984/meridian/actions/runs/53184972446). Bekannte historische Daten, 50 überlappende Auswertungen und eine nachträgliche Reihenfolgekontrolle. Keine unabhängige Bestätigung oder Suche nach optimalen Schwellen.

## GT91–110 · Nur BTC-Abwärtsphasen

[Guide110](../guide110) mit 20 Märkten ab 2024 und [Guide210](../guide210) mit zehn weiteren ab 2022, jeweils bis November 2026, einschließlich der dort genannten Einschränkungen. Nur Trades bei BTC-Veränderung unter −2 % über 168 Stunden. 8 bzw. 16 Basispunkte je Seite plus Funding. 1 R ist das anfängliche Risiko mit Plankosten. Die Ergebnisse sind Summen paralleler Signale.

Filter fordert mindestens 0,5 ATR Ausbruchsabstand. Halb nimmt jeden Trade mit halbem Einsatz. Gerade und ungerade wechseln anhand der chronologischen Nummer ab eins, bei Gleichstand alphabetisch. Pause lässt alle aus. Die zwei rückblickenden Kontrollen verteilen die Anzahl der vom Filter behaltenen Einheiten gleichmäßig über alle oder je ISO-Woche und Richtung. N zählt positive Gewichte. ex10 entfernt die zehn besten gewichteten Beiträge. Diese Kontrollen erfordern im Voraus unbekannte Handelszahlen.

Auf dem Transferpanel gewinnt der Filter 28,53 R gegenüber −3,33 R bei halbem Einsatz, aber die Wochenkontrolle erreicht 38,63 R. Ohne die zehn besten Trades verliert der Filter 45,87 R. Auch die nur auf Long begrenzte Teilgruppe dreht zwischen den Panels von −24,39 auf +32,44 R.

## LF61–75 · Warnung statt eigenem Trade

[Guide50](../guide50/LF.md) enthält 751 gerichtete Stunden an 35 Monatsersten. 236 haben einen Liquidationscluster und abnehmendes BTC Open Interest. LF61–65 misst die Bruttobewegung in Impulsrichtung von Minute 20 bis 55 im gleichgewichteten Korb aller 19 Altcoins. Positive Bewegung belastet Gegenpositionen. Prozentwerte zählen positive Bewegungen. Die übrigen 515 Stunden sind eine beschreibende Vergleichsgruppe.

LF66–75 blockiert neue Gegensignale ab Minute 20 für genau eine Stunde. Ohne erfasste Warnung bleibt der Einstieg unverändert, auch außerhalb der Stichprobe. Kein Verkauf offener Positionen. Δ ist das vermiedene Ergebnis mit umgekehrtem Vorzeichen bei 100 USDT je Signal ohne Kapitalgrenze. Nur zehn von 3.582 Signalen liegen im Sperrfenster, darunter sechs Gewinner. Für ALGO fehlt jede Überschneidung. Die geringe Abdeckung erlaubt keine Hochrechnung auf eine kontinuierliche Überwachung.

## PF61–75 · Gemeinsame Nominalgrenze

Jährlich eigener Start bei 1.000 USDT, keine Wiederanlage. Einstiege Januar bis November des jeweiligen Jahres, Trendpositionen aus 2024 und 2025 dürfen bis zur Abrechnung im Dezember auslaufen. Jahresenden der Simulation sind Endstände dieser Kohorten. 11 bzw. 22 bp je Seite einschließlich Slippage, zuzüglich historischem Funding. Modellöffnungen und Stops ohne Orderbuch oder Latenznachweis. Die Nominalgrenze ersetzt keine Begrenzung des tatsächlichen Stopprisikos.

- Binance USD-M. [ALGO-Basis](https://github.com/Achi1984/meridian/tree/5e91fc79d03ded703b20a8a09414698ffdb38898/research/btc21-30) nach 15-Minuten-Kerzen mit BTC20-Aufwärtszustand vor Einstieg und 120 bzw. 240 Minuten Haltedauer. 62 Zeitpunkte, Ein- und Ausstiegspreise sowie Funding 2026 für ALGO 120 gegen die gespeicherte Referenz geprüft.
- [WLD-Basis](https://github.com/Achi1984/meridian/blob/95cb1cf1c913d03599ec00a445e31379a2eede5e/scripts/research/wld_gate_replay.py) auf Binance übertragen. 48 abgeschlossene 30-Minuten-Kerzen vor dem Ausbruch, nächstes Open, 2 % Stop, 6 % Ziel, spätestens 24 Stunden, Gegensignal dreht. Stop vor Ziel. Funding bei ALGO und WLD zum Kerzenopen angenähert. Keine Auswertung realer Bot-Fills. Trend aus Guide20 unverändert, ohne zusätzlichen BTC-Filter.
- 100 USDT fest oder höchstens 10 % des Anfangskapitals je Trade, gemeinsam höchstens 300 USDT Nominal. Freigabe am modellierten Ende. Coin nur einmal belegt. Bei Gleichstand ALGO 120, ALGO 240, Trend alphabetisch, WLD. Restbudget ggf. anteilig. Doppel, Null, Voll und Warn zählen Ausschlüsse. DD ist der maximale Rückgang in USDT auf geschlossenen Ergebnissen. ex3 entfernt drei beste Beiträge ohne Neubelegung.
- Kelly schätzt für jede Strategie aus allen strikt früher beendeten Modellsignalen des Jahres, auch übersprungenen, ein Viertel des mittleren Nettoertrags geteilt durch den mittleren quadrierten Ertrag. Ab 30 Abschlüssen mit n/(n+30) gewichtet und auf 0 bis 10 % begrenzt. Das gemeinsame Budget berücksichtigt keine Kovarianz. Im Kostenstress werden Gewichte neu berechnet. Warnung verwendet feste Größe, beide kombiniert Kelly und Warnung, ohne240 ist Fix ohne ALGO 240.
- 2026 entfallen bei Kelly −104,29 USDT auf Trend, −50,38 auf WLD und +1,09 auf ALGO 120. ALGO 240 erhält bei Fix keinen Platz. Deshalb zusätzlich und nachträglich Vorrang bei Gleichstand vertauscht. Dies ändert auch spätere Belegungen. Der Endstand sinkt in jedem Jahr. Das belegt keine isolierte Überlegenheit einer Haltedauer.

## Wiederholung mit Python 3.12 aus diesem Ordner

```sh
python -m unittest -v
python study260.py > Ergebnisse.md
```

Für den Neuaufbau in einer Arbeitskopie fetch260.py jeweils mit 2024, 2025 und 2026 ausführen und die Standardausgabe in part2024, part2025 und part2026 speichern. Anschließend python prepare.py ausführen. pins.json und entries.csv mit der gespeicherten Fassung vergleichen. 175 verschiedene öffentliche Archive.

Optional für cross260.py die Funktion aus [Claude #3661](https://github.com/Achi1984/meridian/actions/runs/53184897552) als kref.py und [Copilot #3663](https://github.com/Achi1984/meridian/blob/b47ed16c72da1ffe87b4a0b4d2ee30960bbcb636/research/guide260-copilot/wref.py) als wref.py ablegen. 13.843 Kelly-Aufrufe und 3.582 Zeitfensterentscheidungen stimmen überein. Diese Prüfungen betreffen die zwei Funktionen.
