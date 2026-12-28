# Meridian ECO91–95 · Offline-Abnahme 28.12.2026

Python ab 3.11, nur lokale Standardbibliothek. GitHub enthält nur Prüfcode. Im entpackten privaten Paket aus dem Stammverzeichnis ausführen

    sha256sum --quiet -c pins95.txt
    (cd end95 && python -B -m unittest)
    python -B end95/check.py | cmp - results95.json

ECO91 übernimmt die eingefrorene ALGO-240-Bedingung aus proof/algo.txt. Das Fenster endet vor dem modellierten Einstieg. Der frühere Kontrollpunkt belegt die Verfügbarkeit der Daten spätestens zu diesem Zeitpunkt. Er belegt weder den Empfang eines Signals noch die Ausführung. Die vier vorhandenen Dezemberfälle dienen ausschließlich der technischen Prüfung.

ECO92 verlangt vollständige, zeitlich geordnete Angaben mit übereinstimmendem Schlüssel und vollständiger Menge. Der Kontrollpunkt dient als konservative Zeitgrenze. Ein früherer realer Empfang wäre separat zu belegen. Zeitstempel gelten als vorvalidiert und synchronisiert. Die Prüfung authentifiziert keine externen Belege. Keine Preisersetzung.

ECO93 rekonstruiert Schwellenberührungen aus den Tagesdateien von ECO41–45. Die Tagesgrenze liegt bei UTC+8. Für den offenen Short werden die ersten 405 gemeldeten Verkaufskontrakte nach Eingang einschließlich anteiliger letzter Meldung ausgewertet. Das ist ein Umsatzvergleich ohne Ausführungsannahme. Das Tagesbuch für 28.12. UTC war beim Abruf nicht verfügbar.

- https://www.okx.com/api/v5/market/history-trades?instId=WLD-USDT-SWAP&type=2&after=1798418191147&limit=100
- https://static.okx.com/cdn/okex/traderecords/trades/daily/20261217/WLD-USDT-SWAP-trades-2026-12-17.zip?v=1001
- https://static.okx.com/cdn/okex/traderecords/trades/daily/20261222/WLD-USDT-SWAP-trades-2026-12-22.zip?v=1001

ECO94 verwendet die fünf Cubrik-Demoabrechnungen und den heutigen CFD-Regeltext. Nominal aus Teilmengen und Eröffnungspreis. Margin nur rechnerisch. Grenztests nutzen künstliche Lotdaten. Die Kostenobergrenze in Basispunkten gilt je Seite bei gleichem Satz und ohne weitere Abzüge.

ECO95 verwendet ausschließlich synthetische Reservierungen. Einheiten, Zuordnung und Grenzen sind Testwerte. Der SQLite-Test prüft pro Datei den gemeinsamen Grenzwert, die Instrumentengruppe und Duplikate über mehrere Verbindungen. Keine automatische Rücksetzung oder Freigabe. Kein Schutz über getrennte Datenbanken, keine Brokerabstimmung und keine produktive Integration.

Keine Aktivierung, keine neue Strategievariante. Entwicklungsgrenze 30.11.2026, M19.183 eingefroren und 2027 gesperrt. Externe Abnahme bleibt offen.
