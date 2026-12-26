# MQ06 bis MQ10 · 26. Dezember 2026

Entwurf zu #2598 auf #2569. Nicht mergen oder aktivieren. Historische Forschung, 2027 Europe/Vienna gesperrt. Keine Freigabe und keine Regeländerung.

- [MQ06 · WLD](wld/README.md) Alle sechs Kerzenmodelle negativ ohne drei beste Gewinne. Empfangsbasierte 30-Minuten-Kontrolle +7,57 USDT, ohne drei −9,80. Keine ausführbaren Quotes.
- [MQ08 · BTC](btc/README.md) Von +47,71 auf −10,76 USDT ohne die beiden größten Gewinne. Kein verlässlicher Einstiegsfilter.
- [MQ09 · ALGO](algo/README.md) Nur 240 Minuten bestehen den kombinierten Stress in beiden kurzen OKX-Fenstern. Im längeren Binance-Vergleich negativer Ertrag. Keine neue unabhängige Stichprobe.

## MQ07 · Gemeinsame Marktbewegungen

Grundlage ist das historische Inventar #2319 vom 23.12.2026 mit unterschiedlichen Endständen, getrennt von den späteren Einzelprüfungen. Nur abgeschlossene Positionen. 52 von 106 Zeilen mit nutzbaren Zeitangaben, 332 Intervalle positiver Länge. Je ein Abschluss in den Modellen WLD, BTC ungated und BTC longOnly innerhalb derselben Kerze hat keine messbare Dauer und entfällt. Identische Größenvarianten, Schattenrechnungen und Portfolios bewusst separat beibehalten, keine Addition ihrer Ergebnisse.

Unter 1.326 Paaren gab es 179 mit mindestens einem exakt zeitgleichen Einstieg in denselben Basiswert und dieselbe Richtung, 188 in derselben UTC-Stunde, 260 mit überlappender gleichgerichteter Haltedauer und 98 mit gegenläufiger. Kategorien können sich überschneiden. 14 Paare hatten im beobachteten Ausschnitt identische Intervalle über alle erfassten Abschlüsse. 41 verschiedene zeitliche Verläufe. Weder wirtschaftliche Unabhängigkeit noch Einigkeit von 41 eigenständigen Signalen ableitbar.

Besonders auffällig waren jeweils elf BTC-Short-Varianten am 14.12. um 03:00, 16.12. um 15:00 und 21.12. um 10:00 sowie zehn ALGO-Long-Varianten am 22.12. um 10:30 und 21:45 (Wien). Die ALGO-Gruppe enthält vier Einzelsimulationen und sechs Portfoliovarianten. Für eine künftige Risikorechnung wäre die gleichzeitige Nettoposition über Konten maßgeblich. Hier fehlen durchgängige Positionsgrößen und tatsächliche Ausführungszeiten.

[Paartabelle](pairs.csv) mit nullbasierten IDs. exact und utc_hour zählen gemeinsame eindeutige Schlüssel aus Basiswert, Richtung und Zeitpunkt bzw. Stunde. i_within_24h zählt Einstiege von i mit mindestens einem passenden Einstieg von j unter 24 Stunden Abstand. union_overlap_ms misst gemeinsame Zeit irgendeiner Position ohne Doppelzählung. same_asset_side_ms und opposite_asset_side_ms summieren Dauer je Basiswert und Richtung und können deshalb größer ausfallen. Intervalle links geschlossen, rechts offen. Unterschiedliche Märkte mit gleichem Basiswert zusammengefasst. Kerzenanfänge und Buchungszeiten sind Modellzeitpunkte.

[Quellen](origins.csv) nennen die archivierten Zustände. Für Reversal und Portfolio stammen die Zeitpaare aus events im jeweiligen Commit, für Maker aus position.at bis at, sonst aus den geschlossenen Journalen. ALGO und WLD aus ../mq/input/algo_trades.json und books.json. Die Eingabe intervals.csv enthält die übrigen nutzbaren Zeitpaare. Gridzyklen, reine Ergebnisstände und Berichte ohne verifizierte Zeitpaare wurden nicht imputiert.

## MQ10 · Privates Prüfregister

Die private Auswertung bleibt außerhalb des Repositorys. Ergebnis je Reihe ist der wichtigste Befund zur Beleglage. 29 Zeitverläufe geprüft, 17 mit gleichem Verlauf, 3 mit Fundinglücke, 3 unvollständig, 19 ohne aufbereitetes Journal, 17 ohne Abschlüsse, 18 ohne Angabe der Abschlusszahl. Gleiche Intervalle zusätzlich separat markiert. Geprüfte Zeitpaare belegen weder Rentabilität noch Ausführbarkeit. Kein vollständiges aktuelles Betriebsinventar. Die drei späteren Einzelanalysen oben haben Vorrang gegenüber den historischen Zeilen.

Aus scripts/mq_next mit Python 3.12 vor dem Stichtag ausführen. Die optionale Rangliste ist per Prüfsumme gebunden. Private CSV außerhalb des Repositorys aufbewahren.

    python quality.py
    python quality.py --rank /lokal/Meridian_Rangliste_2319.csv
    python -m unittest -q
    python -m unittest discover -s wld
    python -m unittest discover -s btc
    python -m unittest discover -s algo


Claude #2600, Commit 2c1f3f7e931bc16119bb601711cc9b15fe2b2597. Mit separat bereitgestelltem scripts/mq10_reference prüft PYTHONPATH=../mq10_reference python quality.py --check die Überschneidungsdauer bei allen 1.326 Paaren. Kein Unterschied. 13 Referenztests und 22 eigene Tests bestanden. Keine unabhängige Prüfung der Marktdaten oder Ausführungen.
