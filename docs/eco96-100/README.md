# ECO96–100 · Isolierter Prüfstand

Stand 28.12.2026. Nur Python 3.11+ und lokale Dateien. Die Eingaben sind ausschließlich im privaten Prüfarchiv enthalten. Keine Aufträge, Verbindungen, Aktivierungen oder Änderungen am Botbetrieb. Dezember nur Betriebsprüfung, Entwicklungsgrenze 30.11.2026. M19.183 eingefroren, 2027 gesperrt.

    sha256sum --quiet -c pins100.txt
    (cd end100 && python -B -m unittest)
    python -B end60/replay60.py | cmp - replay60.json
    python -B end60/gate60.py | cmp - gate60.json
    python -B end100/audit.py | cmp - results100.json

ECO96 spielt die vier bereits dokumentierten Fenster mit jeweils 97 abgeschlossenen ALGO-Kerzen ein. Der vorherige Kontrollpunkt dient als konservativer gemeinsamer Eingangszeitpunkt des Pakets. Sequenznummern sind synthetisch. Er beweist keinen tatsächlichen Empfang. ECO97 nutzt für die vollständige Kette ausschließlich künstliche Daten. Bestätigung erfordert Zeitfolge, eindeutige Teilbelege und die vollständige Stückzahl. Zehn Einheiten pro Kontrakt und sieben Basispunkte entsprechen dem bisherigen ALGO-Modell.

ECO98 vergleicht Umsätze aus zwei überlappenden Abfragen derselben Quelle. Der neue Ausschnitt steht in raw100/tape.json. Umsätze sind kein ausführbares Buch. Bei der Abfrage am Morgen des 28.12. lieferte das UTC-Tagesarchiv HTTP 404.

- https://www.okx.com/api/v5/market/history-trades?instId=WLD-USDT-SWAP&type=2&after=1798418181147&limit=100
- https://static.okx.com/cdn/okx/match/orderbook/pro/L2/400lv/daily/20261228/WLD-USDT-SWAP-L2orderbook-400lv-2026-12-28.tar.gz

ECO99 prüft den Gesamtetat in ganzzahligen Test-Cents. Simulierte Prozessabbrüche vor und nach Commit. Der Zähler für Wiederherstellungen erfordert einen extern bekannten Sollstand. Ein gemeinsam zurückgesetzter Sollwert bleibt unerkannt. SQLite schützt hier nur eine lokale Datei. Die Gruppengrenzen aus ECO95 wurden separat getestet. Keine Freigabe reservierter Beträge, keine Wiederholung bei unklarem Status, keine Börsenabstimmung. Das Modell simuliert keine Hardwarefehler oder echten Aufträge.

ECO100 führt Modellwerte und aktuellere Einzelbewertungen getrennt. Unveränderte Freigabehürden inklusive unabhängiger Gegenprüfung. Alle Kandidaten bleiben gesperrt.
