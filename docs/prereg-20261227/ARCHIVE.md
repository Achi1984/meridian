# #3031 · Neun Lücken im Archivbestand geschlossen

Der private UTC-Auszug bis einschließlich 30.11.2026 wächst von 568 auf 577 Datendateien. Die bisherigen 568 Dateien bleiben bytegleich. Die sechs BTCUSDT-Monatsdateien aus einem separaten lokalen Futures-Bestand umfassen Januar 2022 sowie April, Juli, August, September und Oktober 2023. Für ALGOUSDT betreffen die drei nachgereichten Prüfsummen den 04.05.2022, 11.02.2023 und 12.03.2026.

Für alle neun Dateien wurden am 27.12.2026 die offiziellen .CHECKSUM-Dateien bei Binance Vision separat abgerufen. [Herkunft und Abrufadressen](archive_summary.json) · [SHA-256 und Dateinamen](archive_pins.sha256). Zu jeder ZIP stimmen Anbietername, Prüfsumme, CSV-Mitglied und Zeitraster. Die 17.664 Viertelstunden und 864 Fünfminutenwerte sind vollständig und eindeutig. Die Datei vom 12.03.2026 enthält ungeordnete Zeilen und bleibt wie geliefert. Die Rasterkontrolle sortiert nur eine Kopie der Zeitstempel.

Zwei getrennte lokale Aufbauten aus den beiden Vorgängerarchiven ergaben denselben Manifesthash. Ein unabhängiger Nachweis für sämtliche Handelsereignisse, die historische Veröffentlichung und Lizenzrechte steht aus. Keine Neuabrechnung. Die Prüfsummenabfrage bestätigt den zum Abrufzeitpunkt veröffentlichten Inhalt. Andere Quellen bleiben unverändert. Eine Vollabnahme von RE134 und M19.183 ist damit offen.

## Lokale Prüfung

Python 3.11 oder neuer ohne Zusatzpakete. Für die Verifikation genügt der entpackte neue Bestand in NEU.

```sh
python3 -m unittest -v test_archive_patch
python3 archive_patch.py "$NEU"
```

Zum erneuten Aufbau ALT als entpackten 568er-Auszug bereitstellen. In QUELLE die neun ZIPs unter den Originalnamen aus archive_pins.sha256 samt jeweils gleichnamiger .CHECKSUM-Datei ablegen. Die Adresse der zugehörigen ZIP entspricht der Prüfsummenadresse aus archive_summary.json ohne die Endung .CHECKSUM. ZIEL muss neu sein.

```sh
python3 archive_patch.py "$ALT" "$QUELLE" "$ZIEL" > rebuilt.json
diff -u archive_summary.json rebuilt.json
python3 archive_patch.py "$ZIEL"
```

Nur Metadaten und Prüfcode in Git. Keine Weitergabe der Rohdaten an Dritte.
