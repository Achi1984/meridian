# ECO126–130 · Meridian · 28.12.2026

Prüfstand 11:30 Uhr Wien. Dezember ist ausschließlich Betriebsdiagnose. Keine neue Modellwahl. Keine Freigabe. Quellstände der vier ALGO-Konten in der Reihenfolge 60, 120, 240 und 480 Minuten.

- 5d335f654dc025c0c2391666cf730467879f91d1
- 51f2e9e7bff42274682f7154742d27b66100a16a
- b9cf035d3fbfcf36a8d2b63b8062ebbe08100a03
- 3e04f3b4e3127f55dd3978cb05463680fcc22006

## Offline wiederholen

Python 3.11 oder neuer mit Standardbibliothek im entpackten privaten Paket. GitHub enthält nur Code und Methodik.

    sha256sum --quiet -c pins130.txt
    (cd end130 && sha256sum --quiet -c SHA256SUMS && python -B -m unittest -q)
    python -B verify130/journal.py | cmp - verify130/accounts.json
    python -B end130/audit.py | cmp - results130.json
    python -B end130/close.py raw130/v12-algo-240/52266938593-1.json

Für die unabhängige erneute Rekonstruktion aus Tagesarchiven beide vorhandenen Meridian_OKX_L2_Dezember_Teil*.zip in books120/Meridian ablegen.

    python -B verify130/review.py | cmp - verify130/books.json

## Grenzen

ECO126 prüft mit close.py eine später verfügbare lokale Kopie der Abschlussereignisse. Das übergebene Einstiegsprotokoll liefert pending. Der für 14:15 Uhr Wien erwartete Modellzeitpunkt belegt weder das Vorliegen eines Abschlusses noch einen Ausführungskurs. Die Rechnung prüft gebuchtes Funding, keine unabhängigen Abrechnungen. Kein Scheduler und kein Zugang zum Handelssystem.

ECO127 rechnet für einen festen Preis mit vollständigen Kontrakten und einem Budget einschließlich Einstiegsgebühr. Weder ein Liquiditätsnachweis noch eine Änderung der Botgröße. ECO128 trennt realisierte Werte und offene Bewertungen einschließlich Ausstiegsreserve. Doppelte Gebühren lassen das gebuchte Funding unverändert. Ohne besten Trade ist eine getrennte Sensitivität. Gleiche Einstiegszeiten werden gruppiert. Auch sieben Zeitpunkte garantieren keine Unabhängigkeit.

ECO129 vergleicht vier Konten mit einer zweiten Codex-Implementierung ab Paperjournal. Vier frühere 240-Minuten-Buchpaare werden ab Originalarchiv mit festen Mengen, einem Sekundenversatz, sieben Basispunkten je Seite und Funding über den Markpreis der Abrechnungsminute geprüft. Das ist eine eigene späte Ausführungsdiagnose. Der erste Fall überschreitet das Einsatzlimit. Die Summe der übrigen drei ist keine vollständige Rendite. Vergleich mit dem unveränderten Vorbefund in ledger125.json. Claude- und Copilot-Abnahme offen.

ECO130 empfiehlt keine Kapitalfreigabe. Stärkste Konzentration zeigt der jüngste gleichzeitige Einstieg. Dieselbe Marktbewegung wirkt auf mehrere Konten. Keine Addition der Ergebnisse zu einem Portfolio. Zeitgleiche Signale sind für den Nachweis gemeinsam zu betrachten. Alle laufenden Bots bleiben unverändert. M19.183 bleibt eingefroren und 2027 gesperrt.
