# QF161–170 · Zeitpunkt und Tiefe der Orderbücher

Vorab #3424. Offline-Auswertung der bestehenden QF71-Abfragen und der QF111-Zusatzbücher aus QF81. Keine Änderung der Erfassung. QF111 fragt bereits eine halbe Sekunde nach dem Lesen der Modellzeile und nochmals zur Sekunde 38 ab, soweit die Minute reicht.

## Befund am 31.12.2026 UTC

| Fenster je Arm | Modellminuten | QF71 allein | Zusammen | Gemeinsame Minuten aller Arme |
|---|---:|---:|---:|---:|
| QF131 bis 15:42 exklusiv | 191 von 3822 | 1 | 76 | 76 |
| 16 bis 23 Uhr exklusiv | 419 von 420 | 3 | 419 | 418 |

Zeitgleicher Vergleich innerhalb jeder Zeile. Keine Addition der Arme. Im zweiten Fenster fehlt ALGO 120/240 um 16:00 (Fehler beim Entpacken eines leeren Ergebnisses) und WLD um 22:30 (price). Die genaue Ursache ist offen. Die ursprüngliche WLD-Warnung über 131 Kontrakte hat an beiden Endpunkten kein striktes Buch. Für das zweite Fenster liegt hier kein zugehöriges fixiertes Journal vor. Keine Aussage über Gewinn oder Füllung.

## Verfahren

* QF161–164 verwenden je Minute dieselbe erste Modellzeile nach QF91. Bei Lücken kein Wechsel zur nächsten Probe. own_trigger_minutes zählt vorhandene Zusatzproben aus dem ausgewählten Lauf. Bei überlappenden Läufen berücksichtigt QF111 auch Bücher anderer Quellen. Latenz misst Modellempfang bis Buchantwort in Millisekunden, nur bei beidseitig gültiger Probe, Quantile nach nächstem Rang.
* QF165–168 prüfen je Seite einen Kontrakt nach QF111. Erstes Buch mit Anfrage strikt nach Modellempfang, Antwort in derselben Minute, Börsenzeit nach Modellempfang bis einschließlich Antwort. Ungültige Erstbücher werden nicht ersetzt. Für bestätigte erste Warnungen mit identischer dokumentierter Kontraktzahl wird die volle Größe an beiden Endpunkten samt Gebühren, vor Funding, gegen QF131 geprüft. Nicht reproduzierbare Fälle bleiben getrennt.
* QF169–170 weisen Modellfehler, fehlende Trigger, Übergänge, Lückenserien und die gemeinsame Abdeckung aus. Das zweite Fenster umfasst die vollen Stunden nach dem ursprünglichen Stichtag bis zur letzten bei Auswertung verfügbaren vollen Stunde. Technische Diagnose, kein unabhängiger Strategietest.

Im vollständigen Checkout ab #3421 im Verzeichnis ausführen.

    python3 -B -m unittest
    python3 -B timing.py audit.json ARCHIVE manifest.json > result.json
    diff snapshot.json result.json

audit.json stammt aus QF131-Lauf 52992829066. ARCHIVE enthält ZIP-Dateien aus den geplanten Erstläufen auf main. Dateinamen und SHA-256 stehen im Manifest, mittlerer Zahlenblock ist die GitHub-Run-ID. Artefakte sind zeitlich begrenzt. Für weitere Prüfungen eine neue Manifestkopie mit geprüften Erstarchiven unter extension und festem halboffenen window in UTC-Millisekunden verwenden. original und audit bleiben der historische Kontrollfall. Kein laufender Dienst und keine neuen Zeitpläne.
