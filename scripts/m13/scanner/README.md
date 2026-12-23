# M13.03 · Scannerabdeckung

Lokale Diagnose mit Python 3.11 oder neuer. Die beiden Eingaben sind Kopien von `paper-dashboard-data:spot-discovery.json` und `v12-data:output/report.json`. Das Programm liest ausschließlich diese Dateien. Es verändert keine Kurse, Zuordnungen oder Bots.

```sh
python coverage_m13.py spot-discovery.json report.json
python -m unittest discover -v
```

## Stichprobe am 23.12.2026 (UTC)

- V12 um 20:21:30. 999 Ränge, Rang 751 fehlt, 951 aktuell, 48 veraltet. 109 von 109 angefragten OKX-Fenstern vollständig. 91 Zuordnungen stammen aus der temporären Erweiterung.
- Spot-Discovery um 20:47:16. 1.000 eindeutige Ränge, 954 frische Kurse, 46 veraltet. Die alternative Prüfung um 20:47:17 meldet 44 ohne eindeutigen unterstützten Kontrakt, einmal geringe oder unbestätigte Liquidität und einmal fehlenden beidseitigen Handel im Stundenfenster. Kein veralteter Wert erhält einen Ersatzpreis.
- Der Discovery-Pilot der Ränge 101 bis 1.000 hat 18 bestätigte Zuordnungen. Sein Abfragelimit liegt bei einem Markt je Lauf. Die frühere V12-Erweiterung liefert 89 zusätzliche Kandidaten für eine erneute Prüfung durch den Datenanbieter. Zwei mehrdeutige Symbole bleiben ausgeschlossen. Die beiden Läufe haben verschiedene Zeitstände. Aus diesen Zahlen lässt sich kein Anstieg der handelbaren Abdeckung ableiten.

## Verwendung

Die Liste `recheck_only` enthält nur Provider-ID, aktuellen Rang und zu prüfendes Handelspaar. Berücksichtigt werden im V12-Bericht zusätzlich bestätigte IDs mit zwölf lückenlosen 5-Minuten-Kerzen und einem höchstens eine Stunde älteren Berichtszeitpunkt. Die Primärquote muss zur Aufnahme im Snapshot gültig und höchstens 30 Minuten alt sein. Vor einer operativen Verwendung sind erneute Identitätsbestätigung, Live-Instrumentenstatus, aktuelle Kurse und Liquiditätsprüfung erforderlich. Die Auswertung gilt für den Zeitstempel des Snapshots, nicht für die Uhrzeit des späteren Aufrufs.
