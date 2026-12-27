# ECO56–60 · ALGO 240 · 27.12.2026

Offline-Betriebsprüfung der vier früheren Paper-Ereignisse. Keine neuen historischen Varianten, Optimierung, Orders oder Aktivierungen. Daten für Entwicklung enden am 30.11.2026. M19.183 und die Sperre 2027 bleiben unverändert.

## Reproduktion

Python 3.11+ mit Standardbibliothek im Verzeichnis end60 des entpackten privaten Pakets. Der GitHub-Zweig enthält nur Prüfcode und Dokumentation. Keine Netzverbindung erforderlich.

    sha256sum -c SHA256SUMS
    python -B -m unittest -q
    python -B synthetic60.py
    python -B slices60.py ../raw60 /tmp/new60
    cmp /tmp/new60/manifest.json ../l260/manifest.json
    python -B clock56.py > /tmp/clock56.json
    python -B replay60.py > /tmp/replay60.json
    python -B counter59.py ../raw60 > /tmp/counter59.json
    python -B gate60.py > /tmp/gate60.json
    for s in clock56 replay60 counter59 gate60; do cmp /tmp/$s.json ../$s.json || exit 1; done
    python -B report60.py > /tmp/report60.html

Binäre gzip-Prüfsummen setzen identische gzip- und Python-Versionen voraus. Die zwei unabhängigen Buchrechnungen vergleichen Dezimalbeträge, Mengen und Zeiten exakt.

## Festgelegte Annahmen

ECO56 aggregiert je 97 Kerzen aus dem OKX-Handelsarchiv und prüft Funding und vorherige Ledger-Prüfsummen. Zwei überlappende Kerzen enthalten minimale Dezimalartefakte. Die Normalisierung auf den Tick toleriert höchstens 1e-15. T ist die auf Millisekunden abgerundete GitHub-Ausgabe des vorigen Laufs. Sie belegt vorhandene Eingaben. Ein lokaler Signalentscheid oder Empfang des Börsenbuchs ist damit nicht belegt.

ECO57 nutzt die letzte vollständige Verkaufsseite strikt vor T. Maximale ganze Kontrakte zu je 10 ALGO aus der sichtbaren Tiefe einschließlich 7 Basispunkten Gebühr, Budget je Fall höchstens 1.000 USDT und höchstens der vorherige Paper-Barbestand. Kein nachträgliches Verkleinern. Die Kontraktspezifikation ist eine archivierte Annahme.

ECO58 verwendet einheitlich eine Sekunde als angenommene Reaktionszeit. Erstes vollständiges Buch strikt danach für die unveränderte Menge. Modellierter Ausstieg bleibt am ursprünglichen Start plus 240 Minuten zuzüglich derselben Latenz. Dadurch ist die Haltedauer kürzer. Keine Warteschlangen-, Teilausführungs- oder Uhrensynchronisationsgarantie. Keine Aussage über den isolierten Ertrag einer Beschleunigung.

ECO59 berechnet dieselben Fälle separat aus den unveränderten Tagesarchiven. Funding im Fenster nach Einstieg bis einschließlich Ausstieg zum Markpreis der Minute. Stress verdoppelt Gebühren, Abweichungen zur Buchmitte und belastendes Funding. Der Stressbedarf beim Einstieg enthält nur die Kaufseite, entsprechend der bisherigen additiven Stressrechnung. Die archivierten Claude- und Copilot-Module testen 27 künstliche Long-Fälle. Ihre Testgrenze von 500 ist keine Meridian-Handelsregel. Keine externe Abnahme.

ECO60 weist Überschreitungen aus, ohne sie durch spätere Mengenwahl zu beseitigen. Die drei im Normalfall passenden Ereignisse sind eine Teilrechnung mit unabhängigen Ausgangsbeständen. Kein fortgeschriebenes Konto. Sämtliche Fälle bleiben in der Dokumentation. Vollkosten, Steuern, reale Ausführung und statistischer Nachweis offen.
