# Meridian Achi · Dashboard · Interne Abnahme nach Build 14

Basis ist #3092. Die endgültige Buildnummer kommt aus GITHUB_RUN_NUMBER des Signierlaufs. Auch reine Prüfläufe verbrauchen eine Laufnummer. Vor dem Upload den festgelegten APP_SHA und die bisher verwendeten Buildnummern prüfen.

## Prüfumfang

Home, Paperberichte und Filter, gemeinsame Risikobelegung, V12-Vergleichsgruppen und exakter Vergleich der drei freigegebenen Forschungsphasen. UTC-Monatsgrenzen, Wiederanmeldung zum Stichtag, feste Archivquelle und Trennung von Betrieb und geschützten Tests prüfen. Keine Änderungen an der Ausführung oder dem Depotabruf. Testhinweise in Beta-de.txt.

**Rückmeldung** — Gerät, iOS-Version, Build, Ansicht, erwartetes und tatsächliches Verhalten nennen. Nur anonymisierte Testdaten und Aufnahmen. Keine Zugangsdaten, Wallet-IDs oder Depotwerte einreichen.

## Abnahmeprotokoll

- [ ] Commit, Prüfer, Xcode-Version, Zielgerät und iOS dokumentiert.
- [ ] Unsignierter Release-Build mit passender Bundle-ID und vollständigem Paket. Version 1.0 und at.meridianachi.mobile prüfen. Beim Archivieren die Laufnummer verwenden.
- [ ] Simulatorstart, Testprotokoll, sechs Strategie-, sechs Budget- und vier WLD-Aufnahmen auf Lesbarkeit geprüft. Beim Wechsel in den Hintergrund verdeckt die App sensible Ansichten.
- [ ] Physisches Gerät mit autorisiertem Testzugang geprüft. Face ID, Sperren, erneutes Anmelden, schlechtes Netz, Sichtschutz und große Schrift geprüft. Gesperrte Bereiche nur mit künstlicher Testuhr im isolierten Test prüfen.
- [ ] Datenschutzangaben einschließlich lokaler Zeitmessung und externer Datenflüsse geprüft. Manifest-Prüfung allein reicht nicht aus.
- [ ] Vorhandenes Team, Signierung, App-Eintrag, Buildnummer und Testberechtigung unabhängig bestätigt.
- [ ] Separate Entscheidung von Christoph vor Signierung, Upload oder Verteilung protokolliert.

Offene Punkte bleiben offen, auch wenn lokale Prüfungen erfolgreich waren.
