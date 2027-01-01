# Guide510 · Wann kommen Shorts zu spät?

[Vorabplan](PLAN.md) · [50 Einzelprüfungen und Nominale](Ergebnisse.md)

**Keine Aktivierung.** Der vorab als Hauptkriterium gewählte RSI trennt Gewinner und Verlierer nicht zuverlässig. Die zweite Diagnose zum Kursverlust ist ein Kandidat für einen vollständigen Folgetest. WLD-Gewinnsicherung und die gemeinsame Kapitalverteilung liefern keine robuste Verbesserung. Historische Binance-USD-M-Simulationen mit mehrfach verwendeten Märkten und Zeiträumen. Teilgruppen überlappen sich. Kein unabhängiger Nachweis.

## GT191–210 · Nur zusätzliche Short-Einstiege

Die 183 Fälle stammen aus [Guide460](../guide460), jeweils nach einem BTC-Rückgang von mehr als 2 % in sieben Tagen. Die ursprünglichen 20 Märkte laufen ab 2024, die zehn weiteren ab 2022 mit sechs fehlenden Marktjahren, jeweils bis November 2026. Nur die durch den vorherigen Signalfilter neu entstandenen Shorts werden betrachtet. Die Ergebnisse sind Beiträge in anfänglichen Risikoeinheiten R mit Funding und 8 bzw. 16 Basispunkten je Seite. Früh bedeutet Stopp in den ersten sechs Vierstundenkerzen. Keine weitere Nachbesetzung.

- Cutler-RSI aus 14 abgeschlossenen 4h-Differenzen. Nach Ausschluss der Fälle unter 30 bleiben −8,86 R bzw. −3,69 R. Die Frühstoppquote nach Ausschluss steigt in der ersten Gruppe und fällt in der zweiten.
- Fall ist der Schlusskursverlust über sechs 4h-Kerzen geteilt durch den Mittelwert der letzten 20 True Ranges. Ab zwei ATR entfallen auf 78 und 56 Trades −29,72 und −14,36 R. Unterhalb bleiben +12,11 und −1,06 R. Ohne die drei größten Gewinner der verbleibenden Gruppen sind es −5,75 und −5,66 R. Die Regel wurde unter mehreren Diagnosen auffällig. Ihre Wirkung auf nachrückende Signale ist offen.
- Druck erfordert mindestens eine abgeschlossene BTC-Stunde mit mindestens 1 % Rückgang und fallendem Open Interest zwischen Minute 05 und 55 in den letzten 24 Stunden einschließlich des Signalendes. [Guide310](../guide310) deckt Januar bis November 2024–26 ab. Bei unvollständiger Abdeckung zählen drei bzw. 35 Fälle separat. Die Näherung misst weder direkte Liquidationen des jeweiligen Coins noch das Ende einer Kaskade.

## LF151–170 · Schutz nach +2 % Kursbewegung

1.211 WLD-Trades Januar bis November 2024–2026 mit der dynamischen Größe von [Guide410](../guide410). Sie bleibt in jeder Variante gleich. base verwendet die ursprünglichen Ausstiege. Erst nach einem 30-Minuten-Schluss mindestens 2 % in Handelsrichtung wird ab der Folgekerze der Stopp auf den Einstieg (flat) oder 1 % Kursgewinn (lock) gesetzt. next schließt stattdessen am Folge-Open. Ursprüngliches Ziel 6 %, Stop vor Ziel, Lücke zum schlechteren Open. Finanzierung bis zum Ausstieg, frühere Schließungen erzeugen keine neuen Trades. Ein Stopp auf Einstieg deckt keine Kosten.

maker kombiniert flat mit dem passiven PF104-Einstieg. 242 Signale verfallen. Die Referenzpreise für Auslöser, Stopps und Ziele bleiben die aktiven Einstiege. ΔExit vergleicht nur dieselben ausgeführten Trades mit den Originalausstiegen der jeweiligen Ausführungsart. Kein Nachweis realer Limitfüllungen. ex3 entfernt die drei besten Trades pro Zeile. 2× verdoppelt die Kosten von 11 bp aktiv und 5 bp passiv auf den jeweiligen Ausführungspreis. Kostengrenze ist der Multiplikator für einen Nettogewinn von null bei sonst unverändertem Verlauf.

flat verbessert 148 von 218 geänderten Trades, kostet jedoch insgesamt 12,10 USDT. lock bringt 2026 zusätzlich 30,81 USDT, kostet 2024 und 2025 zusammen 50,32 USDT. Über alle Zeitfenster erreicht die Basis mit 72,88 USDT die höchste Summe, bei doppelten Kosten −93,95 USDT. Die Gewinnschwelle der Basis entspricht etwa 15,81 bp je Seite.

## PF121–130 · Gleiches geplantes Risikobudget

Für 2025 und 2026 jeweils Januar bis November, 1.000 USDT Start pro Jahr. 100 USDT Referenzeinsatz pro Trade im jeweiligen Vorjahr für die gleiche Zeitspanne. WLD und ETH verwenden den ursprünglichen 30m-Ausbruch aus [Guide360](../guide360), ALGO 120/240 den BTC20-Filter aus [Guide260](../guide260), BTC die ursprüngliche 4h-Trendregel aus [Guide20](../guide20) mit Glattstellung spätestens Ende November. BTC-Ausgänge werden zum Ende der Ausstiegskerze verbucht. Alle Strategien verwenden hier 11 bp je Seite plus Funding. Eine Verdopplung ändert die Nominale nicht.

Für jede Strategie wird die Populationsstandardabweichung der realisierten täglichen USDT-Ergebnisse einschließlich Nulltagen berechnet. Tage enden einschließlich 00 Uhr UTC des Folgetags. Das kleinste Vorjahresmaß wird durch das jeweilige Maß geteilt und mit 100 USDT multipliziert. Die Tabelle zeigt diese Nominale vor der Division durch die Zahl der enthaltenen Strategien. Je Strategie höchstens eine offene Position. Gleiche Summe geplanter Einzelrisiken, keine Anpassung für Korrelation oder laufende Schwankungen. Tatsächliches Risiko kann abweichen. DD ist der maximale Rückgang des realisierten Saldos in USDT. ex3proJahr streicht pro Jahr die drei besten Einzeltrades.

WLD allein erreicht +0,40 USDT über beide Jahresfenster, mit BTC −0,86 USDT. Die Größen sind pro Testjahr konstant. Der WLD-Wert lässt sich deshalb nicht direkt mit LF151 vergleichen, das auch 2024 einbezieht und die Größe bei jedem Einstieg neu bestimmt. Keine Mischung bleibt bei doppelten Kosten positiv.

## Reproduktion mit Python 3.12 im Studienordner

    python -m unittest -v
    python study510.py > Ergebnisse.md

Für den Rohdatenabgleich die Archivteile aus Guide410 und Guide260 nach deren Anleitungen herstellen. python prepare510.py schreibt die drei kompakten Eingabetabellen neu. Die weiteren Quellen liegen im Repository. Optional prüft python cross510.py mit den separat bezogenen Dateien [rsi_ref.py aus Copilot #3741](https://github.com/Achi1984/meridian/blob/901f62da4af1ec8c67552be4e828f230034f3c34/research/guide510-copilot/rsi_ref.py) und [lock_ref.py aus Claude #3739](https://github.com/Achi1984/meridian/issues/3739) die RSI-Werte und die Stoppentscheidungen.
