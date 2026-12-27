# ECO76–80 · Betriebsprüfung vom 27.12.2026

Offline mit Python ab 3.11 im entpackten privaten Paket. Der GitHub-Zweig enthält ausschließlich den Prüfcode, Tests und Dokumentation. Keine Aktivierung. Entwicklung endet am 30.11.2026. Nur vorhandene Betriebsereignisse im Dezember. M19.183 und Beobachtungsjahr 2027 bleiben gesperrt.

    sha256sum -c SHA256SUMS
    (cd end80 && python -B -m unittest)
    python -B end60/replay60.py | cmp - replay60.json
    python -B end60/gate60.py | cmp - gate60.json
    python -B end80/audit80.py | cmp - result80.json

ECO76 nutzt den tabellarisch extrahierten Altstand Meridian_V2_Trades.csv. Keine Fortschreibung aus Heartbeats. ECO77 gruppiert Teilverkäufe nach Agent, Eröffnungszeit, Richtung und Preis. Der nominale Umsatz enthält beide Seiten. 7 und 14 Basispunkte sind reine Sensitivitäten, keine bestätigten Konditionen. ECO78 nutzt die bisherigen ECO60-Buchausschnitte. Protokollzeit und Entscheidung bleiben getrennt. Es gibt keine Änderung der Ordermenge.

ECO79 liest die 70 Journaldateien mit Ausstiegen. Für Einzelmodelle gelten die SHA256 aus single.tsv, für die Mehrwertkonten die GitHub-Stände in multi_refs.json. Maker-Gebühren nach scripts/maker108/engine108.py im Commit 068b8230ae8b8b786fca82b2e9d58664fa0648a3. Im Paket dient der Quelltext allein als Beleg. Funding ist aus Journalen übernommen. Nur bei ALGO im ECO60-Modell wird es aus archivierten Sätzen und Marken neu berechnet.

ECO80 ordnet zunächst Konten mit Abschlüssen nach Netto bei doppelten Handelskosten relativ zum Startkapital. Zusätzlich wird der größte Rückgang des realisierten Kapitals nach zeitgleichen Abschlüssen berechnet. Dieser erfasst keine zwischenzeitlichen offenen Verluste. Risikovergleich nur mit gleicher Bewertungsbasis. Keine Jahreshochrechnung, keine automatische Freigabe. Unabhängige externe Abnahme bleibt erforderlich.
