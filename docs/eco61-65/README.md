# ECO61–65 · Synthetische Prüfung für ALGO 240

Stand 27.12.2026. Nur isolierte Kaufseite. Kein Netz, keine Marktdaten, kein Broker, keine Aktivierung. Weder Produktionsabnahme noch Wirtschaftlichkeitsnachweis. M19.183 und die Sperre 2027 bleiben unangetastet.

## Reproduktion

Im privaten Paket mit Python 3.11+ aus end65 ausführen. Die GitHub-Fassung enthält die neuen Prüfscripte. Der optionale Referenzvergleich benötigt zusätzlich die archivierten Module aus dem privaten Paket.

    sha256sum -c SHA256SUMS
    python -B -m unittest -q
    python -B stress65.py > /tmp/stress65.json
    cmp results65.json /tmp/stress65.json
    python -B references65.py

## Annahmen

ECO61 rechnet in Millionsteln USDT. Ein Preis-Tick entspricht 10 Millionsteln je Einheit, ein Los enthält zehn Einheiten. Je Los wird die Gebühr auf ganze Millionstel aufgerundet. Eingaben sind begrenzte ganze Zahlen. Kaufbudget maximal 1.000 USDT über alle Reservierungen im selben Ledger. Der Grenzpreis und der maximale Gebührensatz sind vorab gesetzte Testeingaben.

ECO62 plant höchstens die gewünschte Menge, abgerundet auf bezahlbare ganze Lose zum Grenzpreis einschließlich maximaler Gebühr. Jeder erlaubte Teilkauf kostet pro Los höchstens die entsprechende Reserve. Zahlungen plus offene Reservierungen bleiben deshalb im Budget. Reicht die Tiefe bis zum Limit nicht aus, verfällt der ungefüllte Rest nach Abschluss. Keine automatische Wiederholung.

ECO63 verwaltet Meldungen pro Auftrag und fortlaufender Nummer. Identische Wiederholungen sind wirkungslos. Preis-, Gebühren-, Mengen- und Sequenzfehler sperren neue Reservierungen. Eine fehlende oder vorläufige Abschlussmeldung hält den Rest reserviert. Freigabe erfordert einen als endgültig markierten, übereinstimmenden Stand. Eine falsch als endgültig markierte Bestätigung kann trotzdem zu früh Kapital freigeben. Späte Widersprüche bewirken eine Sperre. Testannahme ist ein vertrauenswürdiger Absender. Die Simulation erzeugt die Abschlusswerte lokal.

ECO64 prüft 50.000 künstliche Fälle mit Startwert 6501 und sechs Grenzbeispiele. Die unabhängige Referenz nutzt Bruchrechnung und binäre Suche. Die Verteilung ist konstruiert und liefert keine Schätzung von Füllquoten. 27 ergänzende künstliche Long-Abschlüsse mit exakten Gebührenvielfachen nutzen archivierte Module aus Claude PR 2659 und Copilot Commit 6ecd6b0c057bbfd9f7313a0bb8aab90089de834c. Das separate 500-USDT-Testbudget stammt aus dem Referenzmodul.

ECO65 gilt nur für einen einzelnen schreibenden Prozess im Arbeitsspeicher. Keine Wiederanlaufgarantie, keine dauerhafte Sperre, keine echte Orderabstimmung, keine Prüfung der historischen Börsenbedingungen. Kosten für Ausstiege, Funding, Margin und Verlustrisiken sind außerhalb des Kaufbudgets. Keine Live- oder Paper-Freigabe. Unabhängige externe Prüfung offen.
