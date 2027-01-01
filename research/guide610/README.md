# Guide610 · WLD als eigenständige Strategie

[Vorabplan](PLAN.md) · [50 Einzelprüfungen und Zusatzdiagnose](Ergebnisse.md) · [Archivlauf 2023 und 2026](https://github.com/Achi1984/meridian/actions/runs/53199060667) · [2024 und 2025 mit Protokollierung der Abweichungen](https://github.com/Achi1984/meridian/actions/runs/53199220185)

**Keine Aktivierung.** Der eigenständige WLD-Lauf bleibt in jedem Hauptfenster bei doppelten Kosten positiv, verliert aber in den Zusatzfenstern zusammen 14,07 USDT. Das einzige im Zusatz unter Kostenstress positive Ausführungsmodell hängt von wenigen Gewinnen ab. Die Filteridee wurde auf den Hauptdaten entdeckt. Zusätzliche historische Monate sind keine unabhängige Vorwärtsprüfung.

## LF191–210 · Was ändert sich durch die Einstiegssperre?

Haupt umfasst Januar bis November 2024, 2025 und 2026. Zusatz umfasst 3. August bis 31. Dezember 2023 (23) sowie Dezember 2024 und 2025 (D24, D25). Jeder Abschnitt beginnt ohne Position und schließt offene Trades am Ende. Vorlaufkurse dienen nur zur Berechnung. Die Läufe verwenden öffentliche Binance-USD-M-Daten.

all zeigt die neutralen Einstiege aus einem unbeschränkten Lauf. neutral prüft dagegen bei jedem möglichen Einstieg, ob der BTC-Schluss der letzten abgeschlossenen 4h-Kerze relativ zu 42 Kerzen zuvor innerhalb ±2 % liegt. Die Grenze ist inklusive. Bei Phasenwechsel bleibt eine offene Position bestehen. Ein entgegengesetzter Ausbruch schließt sie auch dann, wenn die neue Richtung gesperrt ist.

WLD-Ausbruch am Schluss über bzw. unter den 48 vorherigen 30m-Kerzen, Einstieg am Folge-Open. Stopp 2 %, Ziel 6 %, spätestens 24 Stunden, Stopp vor Ziel, Kurslücken zum schlechteren Open. Nominal min(100, 0,5 / σ) USDT aus der Populationsstandardabweichung der letzten 48 einfachen Renditen, 100 bei σ = 0. Funding zum Open angenähert. Der Ausgangslauf reproduziert alle 1.211 Basistrades aus [Guide560](../guide560) einschließlich ihrer Phasenklassifikation neutral oder nicht neutral.

- 326 neutrale Einstiege der bisherigen Teilgruppe werden zu 358 eigenständigen Trades. 45 kommen hinzu, 13 entfallen. Bei normalen Kosten steigt das Netto von 109,67 auf 112,51 USDT. Bei doppelten Kosten sinkt es von 59,72 auf 57,09 USDT.
- Die 98 zusätzlichen Trades erzielen −0,06 bzw. −14,07 USDT. Davon entfallen 69 auf 2023 und nur 29 auf die Dezemberfenster. Der Dezember 2024 gleicht den Verlust von 2023 nicht aus.

## PF141–150 · Kosten und verpasste Einstiege

Start 1.000 USDT je Fenstergruppe, ohne Wiederanlage. Fix 100 USDT je Trade, Vol dynamisch. Limit versucht passiv 2 Basispunkte vom vorigen Schluss. Am Open bereits marktgängige Limits und bloße Berührungen gelten als verpasst. Für einen Fill muss die erste Minute bei positivem Volumen durch das Limit handeln. Keine Nachorder. Bei Nichtausführung ist das nächste Signal frei. Daher ist die Zahl der Versuche nicht konstant. Stopp und Ziel bleiben am aktiven Referenzpreis. Mix steigt aktiv ein, wenn die jüngsten 24 Renditen stärker streuen als die 24 davor, sonst per Limit. Halb halbiert zusätzlich nur den aktiven Einsatz.

Brutto enthält Funding. Kosten je Seite 11 bp aktiv und 5 bp passiv auf den Ausführungspreis. Ausstieg immer aktiv. 2× verdoppelt Gebühren und Slippage zusammen. DD ist der größte Rückgang des realisierten Saldos. 2×ex3 streicht die drei höchsten Nettoergebnisse bei doppelten Kosten. Alle Beträge in USDT. Minutenkerzen belegen keine Warteschlange, Tick-Rundung, Latenz oder Teilfüllungen.

PF150 ist mit +2,73 USDT das einzige im Zusatz unter doppelten Kosten positive Modell. Ohne die drei besten Trades bleiben −14,45 USDT. Die nachträgliche Aufteilung zeigt −4,11 im Jahr 2023, +7,21 im Dezember 2024 und −0,36 im Dezember 2025. Keine Auswahl nach dem höchsten Einzelwert.

## GT231–250 · Weshalb 2 ATR 2026 schwächer war

Die Tabelle zerlegt die Änderungen des [vollständigen Neulaufs](../guide560/changes.csv) nach Einstiegszeit. R ist das anfängliche Risiko samt Kostenansatz. Vermieden sind entfallene Verluste als positiver Betrag. Verpasst sind entfallene Gewinne. Folge ist der signierte Beitrag der nachgerückten Trades. Δ = Vermieden minus Verpasst plus Folge. Funding und 8 bzw. 16 bp pro Seite. Q4 und H2 enden 2026 im November. ohneTop entfernt den größten entgangenen Gewinner aus der Differenz, ohne-Coin alle Änderungen des betreffenden Coins. Beides sind Diagnosen ohne erneute Signalberechnung.

Auf den 20 ursprünglichen Märkten verhindert der Filter 2026 Verluste in Höhe von 16,74 R, verpasst 25,11 R Gewinn und verliert weitere 2,05 R durch Folgeeinstiege. Q1 erklärt −10,28 der −10,42 R. Ohne den größten verpassten Gewinner bleibt das Delta negativ. Im Transfer über zehn weitere Märkte kippt das Delta dagegen von −0,41 auf +1,71 R, wenn nur der größte entgangene Gewinner unberücksichtigt bleibt.

## Datenqualität und Reproduktion

58.464 Halb-Stunden-Kerzen und die jeweils erste Minute aus 120 Monatsarchiven inklusive Funding. Der erste Abruf stoppte in zwei Jahren wegen dreier abweichender Minuten ohne Volumen am 28.10.2024 um 16:30 und 21:00 sowie am 29.08.2025 um 06:30 UTC. Der zweite Abruf protokolliert die Abweichungen und prepare610.py prüft die Preisübereinstimmung an jedem Ausbruch. Keine der drei Minuten war ein Ausbruchssignal. Eine lag innerhalb einer offenen Position, deren Verlauf aus 30m-Kerzen stammt. trades.csv enthält die Ausführungen und Fehlversuche, identische Vorgänge sind über modes zusammengeführt.

Im Studienordner mit Python 3.12:

    python -m unittest -v
    python study610.py > Ergebnisse.md

Für einen Neuaufbau die BTC-Teile aus Guide210 bereitstellen, dann die generierten Prüfsummen und Trades mit der versionierten Fassung vergleichen.

    for y in 2023 2024 2025 2026; do python fetch610.py "$y" > "part$y"; done
    python prepare610.py

Optionaler Gegencheck mit python cross610.py nach separater Bereitstellung von [entry_ref.py aus Claude #3778](https://github.com/Achi1984/meridian/issues/3778) und [impact_ref.py aus Copilot #3780](https://github.com/Achi1984/meridian/blob/9f6b7036772f731d1658813be1c7db83168bc879/research/guide610-copilot/impact_ref.py).
