# Meridian Achi intern verteilen

## Bei unterbrochener Verbindung

1. Im Release-Issue den App-Commit, den Workflow-Commit und den Link zum [laufenden Job](https://github.com/Achi1984/meridian/actions/workflows/achi-testflight.yml) nachsehen. Fehlende Angaben über die letzten Läufe und den APP_SHA im Workflow ergänzen.
2. Bei laufendem Job den bestehenden Lauf weiter beobachten. Bei ausstehender Freigabe den Teststand und die Autorisierung für genau diesen Build prüfen. Nach einem Upload zuerst in App Store Connect nach der Buildnummer suchen. Ein Verbindungsabbruch ist kein Beleg für einen fehlgeschlagenen Upload.
3. Den letzten bestätigten Stand und den nächsten offenen Schritt im selben Issue festhalten. Statusmeldungen kurz halten und bei Änderungen oder nötigen Entscheidungen senden.

## Pro Version

- App auf dem zuletzt verteilten App-Commit aufbauen. Der Hauptzweig enthält den Verweis auf den iOS-Stand. Offene iOS-PRs vorab vergleichen.
- App-Commit fixieren, Änderungen prüfen und die GitHub-Checks auswerten. Nur einen internen Workflow auf main starten. Simulator und Debug-Build laufen parallel. Keine zweite Xcode-Prüfung bei einer bloßen Simulatorwarnung starten.
- Vor der Freigabe Testergebnis, Paket, Zielgruppe und Freigabeumfang kontrollieren. Die Option temporary_signing wählt das vorhandene ASC_ONETIME-Paar. Nur mit passender Freigabe verwenden. Keine Zugangsdaten protokollieren.
- Nach dem Export die Verarbeitung abwarten. Bei „Ready to Test“ die autorisierte interne Gruppe zuordnen. Erst nach erneutem Laden mit „Testing“ und korrekter Gruppe als verfügbar melden. Installation, Biometrie und Push auf dem Gerät separat bestätigen.
- Zeiten für Entwicklung, GitHub-Checks, macOS-Prüfung, Upload und Apple-Verarbeitung getrennt ausweisen. Überlappungen nicht addieren.

## Vergleich

Bei [Build 21](https://github.com/Achi1984/meridian/actions/runs/52611836409) vergingen vom Start des Mac-Jobs bis zum erfolgreichen Export 16 Minuten 40 Sekunden. 115 Tests waren erfolgreich. Der Zeitraum enthält weder vorangegangene Entwicklungsarbeit noch die anschließende Verarbeitung bei Apple.
