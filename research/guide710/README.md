# Guide710 · WLD und SOL auf Binance und OKX

[Prüfplan](PLAN.md) · [50 Einzelprüfungen und Signalabgleich](Ergebnisse.md) · [Binance-Lauf](https://github.com/Achi1984/meridian/actions/runs/53202245704) · [OKX-Lauf](https://github.com/Achi1984/meridian/actions/runs/53202327242)

**Keine Aktivierung.** Im gemeinsamen Vergleichszeitraum sind die Ergebnisse beider Börsen ähnlich. Die Stichprobe ist klein und die BTC-Referenz identisch. Im Binance-Hauptzeitraum bleibt das Mischmodell bei dreifachen Kosten knapp positiv. Nach Streichen seiner drei größten Gewinne oder in den Zusatzfenstern hält das Ergebnis nicht. Bereits genutzte historische Daten sind keine unabhängige Bestätigung.

## LF231–250 · Vergleich und zusätzliche Zeiträume

WLD und SOL verwenden die [unveränderte Regel](../guide610). Strikter 30m-Schlussausbruch über die Hochs bzw. unter die Tiefs der 48 Vorgängerkerzen. Einstieg am Folge-Open nur bei BTC-Veränderung innerhalb einschließlich ±2 % über die letzten 42 abgeschlossenen 4h-Kerzen. Größe min(100, 0,5 / σ) USDT aus der Populationsstandardabweichung der letzten 48 einfachen Renditen, bei σ = 0 genau 100. Stopp 2 %, Ziel 6 %, Gegensignal oder 24 Stunden. Stopp vor Ziel und Lücken zum schlechteren Open. Ein Wechsel der BTC-Phase schließt keine Position. Ein Gegensignal schließt auch bei gesperrtem Einstieg.

- Haupt umfasst Januar bis November 2024–26, jeweils mit eigenem Start und Abschluss. Binance USD-M aus [Guide610](../guide610) und [Guide660](../guide660). Zusatz umfasst 3. August bis Ende Dezember 2023 (23) sowie Dezember 2024 und 2025 (D24, D25). SOL erzielt 69,25 der insgesamt 72,71 USDT im Jahr 2025. Ohne dieses Jahr bleiben 3,46 USDT vor zusätzlichem Kostenstress.
- BN und OKX vergleichen 15. Oktober bis 30. November 2026 UTC. Beide nutzen dieselbe abgeschlossene Binance-BTC-Historie. Die 30m-Kurse und Fundingzahlungen stammen von der jeweiligen Börse. Die Binance-Periode überschneidet sich mit Haupt, daher nicht addieren. Die separate Auswertung startet ohne Position. Alle 18 WLD-Einstiege und elf der zwölf SOL-Einstiege stimmen in Zeit und Richtung überein. Das prüft die Übertragbarkeit der Signale in diesem Zeitraum. Es ist kein Vergleich tatsächlich erzielter Ausführungen.
- Dec nutzt nur OKX vom 1. bis einschließlich 30. Dezember 2026 mit der dortigen BTC-Serie. Sechs WLD-Trades ergeben +14,70 USDT, vier SOL-Trades +7,35 USDT. Nach den drei besten bleiben +1,02 bzw. −2,15 USDT. Diese zehn Trades reichen nicht zur Bestätigung.

## PF161–170 · Gemeinsame Belegung

Nur Binance, Haupt und Zusatz separat. Startsaldo je Gruppe 1.000 USDT ohne Wiederanlage. Kontrolle begrenzt das gleichzeitig eingesetzte Nominal auf 200 USDT, die übrigen Modelle auf 100 USDT. WLD vor SOL bei Gleichstand. Zuerst werden fällige Ausstiege verbucht. Kein Teilbetrag, keine doppelte Belegung pro Coin. Ungefüllte Limits reservieren eine Minute. Signale kommen aus den einzelnen Strategieverläufen, ein vom gemeinsamen Budget abgewiesener Trade verändert deren spätere Signale nicht. Blockiert zählt Budgetablehnungen, Verpasst die danach noch zulässigen erfolglosen Limitversuche.

Vol handelt aktiv. Limit steht 2 bp vom vorherigen Schluss entfernt und erfordert einen strikten Durchhandel in Minute eins ohne Kreuzung am Open. Mix steigt aktiv ein, wenn die Streuung der jüngsten 24 Renditen höher als die der vorherigen 24 ist, sonst per Limit. Halb halbiert dann zusätzlich die aktive Größe. Ein Limit ohne Fill hat keine Nachorder. Stopps und Ziele bleiben an den aktiven Referenzpreisen verankert. Minutenkerzen belegen keine Teilausführungen, Latenz, Tick-Rundung oder Warteschlangenposition.

Modellkosten auf den jeweiligen Ausführungspreis 11 bp aktiv, 5 bp passiv. 2× und 3× skalieren beide Sätze, echte historische Fundingraten bleiben unverändert und werden mit dem Kerzen-Open angenähert. Es sind einheitliche Szenarien für beide Börsen. Alle Kontowerte in USDT. Spitze bezeichnet das höchste belegte Nominal. DD misst den größten Rückgang des realisierten Saldos. ex3 und 3×ex3 entfernen die drei besten Trades unter den jeweiligen Kosten. ex2025 entfernt nachträglich die Einstiege von 2025. Es erfolgt keine Nachbesetzung.

PF164 erzielt +140,99 USDT bei 33,31 USDT realisiertem Rückgang. Unter dreifachen Kosten bleiben +6,39 USDT, ohne die drei besten Trades −10,29. PF169 verliert in den Zusatzfenstern 16,28 USDT bei normalen Kosten. Das höhere Ergebnis der Kontrolle beruht auch auf der höheren Nominalgrenze.

## GT271–290 · Marktbreite und relative Schwäche

Die 107 Kandidaten aus [Guide510](../guide510) betreffen zusätzliche Shorts nach mindestens zwei ATR Kursverlust bei BTC unter −2 % im Zeitraum Januar 2024 bis November 2026. Sie stammen aus zwei Gruppen mit 20 bzw. zehn Märkten. Die Zahlen sind isolierte Beiträge in ursprünglichen Risikoeinheiten R mit Funding und 8, 16 oder 24 bp je Seite. ex1 lässt den größten Einzelbeitrag weg. Keine neue Signalfolge.

wide1 bedeutet, dass mehr als die Hälfte der übrigen Altcoins im ursprünglichen Panel über sieben Tage gefallen ist. weak1 bedeutet, dass der Zielmarkt im selben Zeitraum schwächer als BTC war. both1 verlangt beides. 0 kennzeichnet das jeweilige Gegenteil. Als Vergleich dienen 18 oder 19 Altcoins. Die vier BTC-Fälle selbst können definitionsgemäß nicht schwächer als BTC sein. Alle 107 Fälle erfüllen wide1. Der Marktbreitenfilter trennt hier keine Gruppen. Für die relativ schwachen Fälle in der ersten Gruppe kippt der Beitrag von −36,09 R in 2024–25 auf +11,46 R in 2026. Im Transfer bleiben 2026 nach Entfernung des besten Falls −1,42 R.

## Reproduktion mit Python 3.12 im Studienordner

    python -m unittest -v
    python study710.py > Ergebnisse.md

Für einen Neuaufbau die Archivteile aus Guide210, Guide360, Guide410, Guide610 und Guide660 nach deren Anleitungen herstellen. Die öffentlichen OKX-Antworten sind auf die benötigten Felder reduziert in WLD.json und SOL.json eingefroren. Beide enthalten je 237 Fundingtermine einschließlich Vorlauf. Der erste Abruf erhielt HTTP 403. Die Wiederholung mit der etablierten Meridian-Kennung lieferte beide Serien. fetch710.py 3 und 4 dienen nur dem erneuten Abruf bei verfügbarer Historie. Die BTC-Kerzen von OKX werden nur für Dec verwendet.

    for i in 0 1 2; do python fetch710.py "$i" > "part$i"; done
    python prepare710.py

Die Eingabetabellen und Prüfsummen mit der versionierten Fassung vergleichen. Optional python cross710.py mit separat bereitgestellten Referenzen [cap_ref.py aus Claude #3830](https://github.com/Achi1984/meridian/issues/3830) und [breadth_ref.py von Copilot #3832](https://github.com/Achi1984/meridian/blob/2beaee17c26a9e3b728513eb5b77d19d6a156502/research/guide710-copilot/breadth_ref.py).

Die unabhängigen Berechnungen aus dem [Claude-Lauf](https://github.com/Achi1984/meridian/actions/runs/53202161518) und dem Copilot-Entwurf stimmen bei 4.613 Budgetentscheidungen über alle Szenarien und 107 Signalprüfungen überein. Alle sechs lokalen Tests bestanden. Tabellen, Prüfsummen und Ergebnisbericht wurden aus den abgelegten Quellen reproduziert.
