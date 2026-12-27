# ECO46–50 · Offline-Ausführungsprüfung

Nur bestehende Dezember-Betriebsereignisse. Keine Signalerzeugung oder Optimierung, Entwicklungsgrenze 30.11.2026. Keine Anbindung, Aufträge oder Aktivierungen. M19.183 und die Sperre 2027 bleiben unverändert.

## Reproduktion

Python 3.11+ mit Standardbibliothek im Verzeichnis end50 des privaten Pakets. Die GitHub-Fassung enthält nur Code und Dokumentation. Frühere Hilfsmodule aus end35, end40 und end45 sind im privaten Paket enthalten.

    sha256sum -c SHA256SUMS
    python -B -m unittest -q
    python -B timing46.py > /tmp/t46.json
    cmp /tmp/t46.json ../timeline46.json
    python -B archive49.py
    python -B replay50.py > /tmp/r50.json
    cmp /tmp/r50.json ../replay50.json
    python -B report50.py > /tmp/report50.html

Für die unabhängige Rekonstruktion ab Tagesdateien RAW auf das Verzeichnis mit den bereits gelieferten entpackten OKX-L2-Tagesarchiven setzen. Der Ausschnittvergleich setzt identische gzip- und Python-Versionen voraus.

    python -B verify48.py "$RAW" > /tmp/check48.json
    cmp /tmp/check48.json ../verify48.json
    python -B extract50.py "$RAW" /tmp/new50
    cmp /tmp/new50/manifest.json ../l250/manifest.json

## Grenzen

ECO46 zerlegt die Uhrzeiten ab der im Journal modellierten Eröffnung. Der nominale Zeitplan ist kein Nachweis der Startursache. ECO47 und ECO48 verwenden das erste vollständige Buch mit strikt späterem Zeitstempel als Bezug plus 100, 500, 1000 oder 3000 ms. Keine Auswahl des besten Szenarios. Die zusätzliche Zeit bis zur Buchaktualisierung steht je Ereignis in gap. Gleiche Kontraktzahlen wie in ECO35 ausschließlich zum Preisvergleich. Die rückblickende Menge und die Signalverfügbarkeit an der Kerzengrenze sind keine zeitgerechten Orderbelege. Der aktuelle ALGO-Prozess könnte diese frühen Zeitpunkte nicht erreichen.

WLD behält alle Einstiegspreise und sieben andere Ausstiege der ECO40-Buchrechnung. Einzige Änderung sind die elf Preise nach der ersten Stoppschwellenberührung. early_touch kennzeichnet eine Berührung vor dem protokollierten Empfang der Einstiegskerze. delta_other summiert die Preiswirkung inklusive Gebühr der übrigen Fälle. Es ist kein neues Portfolio. verify48.py rekonstruiert alle 44 WLD-Buchwerte aus Rohdaten separat. Eine externe Abnahme bleibt offen.

ECO49 prüft gespeicherte HTTP-Antworten. ECO50 verwendet die Gebühren- und Stressannahmen aus ECO40 mit Prüfung der Fundingfenster. Geschätzte Handelsnettos ohne Steuern, Infrastruktur und Arbeitszeit. Keine Aussage zu realen Ausführungen oder statistischer Signifikanz. Freigabe gesperrt.
