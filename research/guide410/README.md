# Guide410 · WLD und Frühstopps

[Vorabplan](PLAN.md) · [50 Einzelprüfungen](Ergebnisse.md) · [Binance-Archivlauf](https://github.com/Achi1984/meridian/actions/runs/53191599398)

**Die Positionsgröße zeigt bei WLD den größten Unterschied.** Die vorgezogenen Ausstiege hängen von Einzelfällen ab. Keine Betriebsänderung. Historische USD-M-Simulation, wiederverwendete Stichproben, keine unabhängige Bestätigung.

## LF111–130 · Welcher Ausstieg hilft?

Basis aus [Guide360](../guide360) für Januar bis November 2024, 2025 und 2026. 30-Minuten-Ausbruch, 2 % Stopp, 6 % Ziel, Gegensignal oder 24 Stunden. Nominal in USDT ist min(100, 0,5 / σ), bei σ = 0 genau 100. σ ist die Populationsstandardabweichung der letzten 48 abgeschlossenen einfachen Halb-Stunden-Renditen. Fix verwendet immer 100. Die Einsätze unterscheiden sich damit auch im Gesamtvolumen.

Ein gegenläufiger BTC-Stundenimpuls ab 1 % bei fallendem Open Interest dient als Näherung für Liquidationen. Ausstieg am nächsten 30-Minuten-Open vor dem regulären Ende. Identische Einstiege, keine zusätzlichen Signale. Funding bis zum Ausstieg am Open angenähert, 11 bzw. 22 Basispunkte je Seite. Long und Short bezeichnen die Seite mit vorgezogenem Ausstieg. Netto umfasst jeweils beide Richtungen. Δ misst die Änderung zur jeweiligen Basis, Δex1 entfernt die beste Verbesserung. ex3 entfernt die drei besten Trades.

Von 1.211 WLD-Trades ändern sich 14 Long und 26 Short. Long gewinnt 3,12 USDT, Short 2,07. Ohne die jeweils beste Verbesserung bleiben −2,81 und −0,62. Der Long-Effekt ist in jedem Jahr positiv, 2026 aber nur zweimal beobachtet. Short verliert 2025 allein 6,62. Auf den zehn anderen Coins bringt Long 31,19 zusätzlich und Short kostet 92,25. Beide Transferergebnisse bleiben insgesamt negativ.

## PF101–110 · Was ist ausführbar?

Start 1.000 USDT über alle drei Zeitfenster, kein Zinseszins. Höchstens 200 gleichzeitig einschließlich reservierter Limits, eine Position je Coin. Bei Gleichstand zuerst WLD, dann LINK, dann DOT. Vorher beendete und zum selben Zeitpunkt auslaufende Trades geben Budget frei. DD misst den größten Rückgang des realisierten Saldos in USDT, ohne offene Verluste. Ende2× verdoppelt die modellierten Ausführungskosten.

WLD steigt von 1.032,12 fix auf 1.072,88 dynamisch und mit Long-Alarm auf 1.076,00. Der gemeinsame Korb verliert in allen Varianten. Maker nutzt dynamische Größen, 5 bp Einstieg, 11 bp Ausstieg, Limit 2 bp vom letzten Schluss, am Open nicht marktgängig und in Minute eins strikt durchhandelt. Keine Nachorder. Stopps, Ziele und Zeitpunkte bleiben an der aktiven Referenz verankert. Bei LINK am 03.11.2025 war die Reihenfolge von Limit und Ziel in derselben Minute unklar. Hier zählen nur Kosten. Minutenkerzen belegen keine Warteschlange, Tick-Rundung, Teilausführung oder tatsächliche Fills.

Bei WLD verfehlt PF105 242 Einstiege mit zusammen +94,59 USDT im aktiven Vergleich PF103. Der Vorteil bei den übrigen Einstiegen gleicht das nur teilweise aus. Endsaldo 1.029,17.

## GT151–170 · Folgen eines abgelehnten Einstiegs

[Guide360](../guide360) liefert 20 Märkte ab 2024 und zehn weitere ab 2022 bis November 2026 mit sechs fehlenden Marktjahren im Transfer. 104 Marktjahre, historisches Funding, 8 bzw. 16 bp je Seite. R entspricht dem anfänglichen Risiko einschließlich geplanter Kosten. Früh bedeutet Stopp in den ersten sechs 4h-Kerzen. Erzwungene Endbewertungen zählen nicht als Stopps.

Veto bei Schluss außerhalb des besten Richtungsviertels und Ausbruch unter 0,5 ATR. screen streicht nur. replay prüft ab der nächsten Kerze wieder alle Signale. Original und Neu zerlegen replay nach Übereinstimmung mit den ursprünglichen Einstiegszeiten. ΔBasis vergleicht dieselbe Teilgruppe, ex10 lässt die zehn besten Trades weg.

Auf den ersten 20 Märkten kosten 248 neue Trades 17,85 R. Der scheinbare Vorteil von 13,38 R kippt auf −4,47 R. Die Frühstoppquote sinkt von 22,41 auf 22,39 %. Im Transfer bleiben +15,49 R, die Quote steigt von 23,53 auf 24,63 %. Kein stabiler Schutz.

## Nachrechnung im Ordner mit Python 3.12

    python -m unittest -v
    python study410.py > Ergebnisse.md

Für einen Rohdaten-Neuaufbau zuerst die Archivteile aus Guide260 und Guide360 gemäß deren Anleitungen herstellen. Dann für i von 0 bis 9 jeweils python fetch410.py i mit Ausgabe nach parti (i durch Zahl ersetzen) und anschließend python prepare410.py ausführen. pins.json für die Minutenarchive sowie beide CSV mit der versionierten Fassung vergleichen. Der Aufbau prüft die Trendarchive und alle 3.439 Basisresultate gegen die Vorläufe.

Optionaler Gegencheck mit python cross410.py nach separater Bereitstellung von delta_ref.py aus dem Patch des [Claude-Laufs](https://github.com/Achi1984/meridian/actions/runs/53191549591) und [passive_ref.py von Copilot](https://github.com/Achi1984/meridian/blob/e6fb7e23fcdc8b3489cc6451056b22229ceec95e/research/guide410-copilot/passive_ref.py). Alle 1.508 Ausstiegsdifferenzen und 3.206 Limitentscheidungen stimmen überein. Das prüft Berechnungen, keine Marktausführung.
