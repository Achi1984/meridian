# Guide660 · WLD-Neutral auf zehn weiteren Märkten

[Vorabplan](PLAN.md) · [50 Einzelprüfungen und zwei Zusatzdiagnosen](Ergebnisse.md) · [Minutenarchivlauf](https://github.com/Achi1984/meridian/actions/runs/53200701097)

**Keine Aktivierung.** Der BTC-Filter verbessert alle zehn historischen Vergleichsläufe bei normalen Kosten. Die Summe ist beinahe null und hängt von SOL ab. Bei dreifachen Kosten sind alle zehn Coins in jeder Ausführungsvariante negativ. Auch WLD verliert im Hauptfenster nach Entfernen der drei besten Trades unter diesem Kostenstress.

## LF211–230 · Unveränderter Transfer

Binance USD-M, je Januar bis November 2024, 2025 und 2026. Jeweils Start ohne offene Position und Schlussbewertung am Ende. base entspricht den 9.619 ursprünglichen Trades aus [Guide360](../guide360). neutral lässt nur Einstiege bei BTC-Veränderung innerhalb einschließlich ±2 % über 42 abgeschlossene 4h-Kerzen zu. Das Signal entsteht durch einen strikten 30m-Schlussausbruch über die Hochs bzw. unter die Tiefs der 48 Vorgängerkerzen. Der Einstieg erfolgt am nächsten Open. Nominal min(100, 0,5 / σ) USDT aus der Populationsstandardabweichung der letzten 48 einfachen Renditen, 100 bei σ = 0. Stopp 2 %, Ziel 6 %, Gegenimpuls oder 24 Stunden. Stopp vor Ziel, Kurslücke zum schlechteren Open. Ein Gegensignal schließt auch bei gesperrtem Neueinstieg. Historisches Funding zum Open angenähert.

- 3.063 Trades erreichen +7,98 USDT gegenüber −926,04 USDT bei 9.619 Trades ohne Filter. Ohne SOL bleiben −64,74 USDT. Die Summen sind Einzelstudien ohne gemeinsames Kapitalbudget. Der Filter reduziert zugleich den Umsatz. Die Daten wurden schon für andere Entwicklungsschritte genutzt.
- SOL erreicht +72,71 USDT, DOGE +51,79, AVAX +44,23 und LINK +6,13. Unter doppelten Kosten bleibt nur SOL mit +9,49 USDT positiv. Selbst dort gehen bei dreifachen Kosten 53,73 USDT verloren.
- Kosten sind die modellierten Gebühren und Slippage bei einfacher Belastung. Netto enthält Funding und Kosten. 2× und 3× vervielfachen nur die Ausführungskosten, bei festen Fills. 2024³ bis 2026³ stehen für die Jahresbeiträge im Dreifachstress. ex3 entfernt die drei besten Trades der jeweiligen Zeile nach dreifachen Kosten, exMonat den besten UTC-Einstiegsmonat und exCoin den besten Markt. Diese Streichungen sind Konzentrationstests ohne weitere Nachbesetzung.

## PF151–160 · Ausführung und Konzentration

PF151–155 rechnen die WLD-Läufe aus [Guide610](../guide610) mit verschärften Kosten nach. PF156–160 summieren die zehn weiteren Märkte. Fix setzt 100 USDT ein, Vol verwendet die dynamische Größe. Limit versucht passiv 2 bp vom vorherigen Schluss. Die Order darf am Open nicht kreuzen und muss in der ersten Minute strikt durchhandelt werden. Verpasste Orders belegen keine Folgekerze. Daher unterscheiden sich auch die folgenden Signale. Schutz und Ziel bleiben am aktiven Referenzpreis. Mix steigt aktiv ein, wenn die Streuung der jüngsten 24 Renditen gegenüber den vorigen 24 steigt, sonst passiv. Halb halbiert dann zusätzlich den aktiven Einsatz.

Aktiv 11 bp je Seite, passiv 5 bp am Einstieg. Unter Dreifachstress 33 bzw. 15 bp. Die Simulation unterstellt sofortige Verarbeitung. Minutendaten belegen keine reale Warteschlange, Tick-Rundung, Teilfüllungen oder Marktliquidität. Der Archivlauf prüft 330 Monatsdateien. issues.csv weist drei unbrauchbare Minutenquoten aus, davon zwei in neutralen Phasen. Dann entfällt der passive Fill. Zwei unklare Reihenfolgen von Limit und Ziel lagen außerhalb neutraler Phasen.

WLD erreicht bei dreifachen Kosten mit Limit +13,27 USDT, ohne die drei besten Trades −3,36 USDT und ohne den besten Monat −2,83 USDT. Die übrigen Varianten bleiben ebenfalls nach beiden Streichungen negativ. In den separat nachgerechneten Zusatzfenstern vom 3. August bis Ende 2023 sowie Dezember 2024 und Dezember 2025 ist jede WLD-Variante unter Dreifachstress negativ. Die Zusatzdiagnosen wurden nach den Hauptauswertungen ergänzt. Keine Freigabe auf Basis eines Einzelwerts.

## GT251–270 · Nachlassender Druck oder Fortsetzung?

Die [Guide560-Regel](../guide560) betrifft zusätzliche Short-Signale nach einem Preisverlust von mindestens zwei ATR bei fallendem BTC. Schnell bedeutet, dass der Rückgang in den jüngsten drei abgeschlossenen 4h-Kerzen größer war als in den drei vorigen. Gemessen wird jeweils der frühere minus der spätere Schlusskurs in Preiseinheiten. Langsam umfasst den Rest einschließlich einer Erholung. Die Varianten sperren nur das jeweilige Muster. Basis sperrt keines, Voll beide. Alle prüfen nach Ablehnung erneut die Folgesignale. Die Zeilen Fälle zeigen isoliert die ursprünglichen 134 Kandidaten vor Sperre. Früh bedeutet Stopp in den ersten sechs Kerzen.

Die ursprünglichen 20 Märkte laufen ab 2024, zehn weitere ab 2022 mit sechs fehlenden Marktjahren. Ende November 2026. R ist das anfängliche Risiko einschließlich geplanter Kosten. Je Seite 8, 16 oder 24 bp, Funding unverändert. Δ vergleicht mit der jeweiligen Basis. Das Bitfeld mask in trend.csv kennzeichnet die enthaltenen Läufe mit 1, 2, 4 und 8 für Basis, Voll, Schnell und Langsam.

Die 65 beschleunigten Fälle der ersten Gruppe verlieren 19,96 R, die 49 der zweiten 18,78 R. Eine verlässliche Fortsetzung ist nicht erkennbar. Das isolierte Veto Schnell verbessert die Gesamtläufe um 11,09 bzw. 12,74 R. Für 2026 sinkt der erste Lauf um 12,33 R und der zweite steigt um 0,68 R. Auch Langsam hat 2026 entgegengesetzte Vorzeichen. Kein stabiler Vorteil einer Aufteilung.

## Reproduktion mit Python 3.12 im Studienordner

    python -m unittest -v
    python study660.py > Ergebnisse.md

Für einen Neuaufbau die Archivteile von Guide210, Guide360 und Guide410 nach deren Anleitungen herstellen. Danach generierte Prüfsummen, Tabellen und Ergebnisse mit der versionierten Fassung vergleichen.

    for i in {0..9}; do python fetch660.py "$i" > "part$i"; done
    python prepare660.py
    python trend660.py

Die zehn Coin-Dateien speichern die neutralen Läufe einschließlich verpasster Orders, identische Vorgänge sind über modes zusammengeführt. Optionaler Vergleich mit python cross660.py nach separater Bereitstellung von [neutral_ref.py aus Claude #3798](https://github.com/Achi1984/meridian/issues/3798) und [stress_ref.py aus Copilot #3800](https://github.com/Achi1984/meridian/blob/497bae87ff48aacbd5662c5de34c63b231eb7f2c/research/guide660-copilot/stress_ref.py).
