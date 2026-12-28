# Meridian Achi · interne Abnahme M3.61–80

Status des Entwurfs am 28.12.2026 · Keine Freigabe. Kein Upload, kein Versand und keine Einladung.

## Entwurf für den internen Test

**Beschreibung** — Meridian Achi zeigt das private Depot und trennt Paperberichte von privaten Positionen. Die Budgetrechnung verwendet Szenarien. Die App hat keine Orderfunktion.

**Was prüfen?** — Vor dem Stichtag im Paper-Cockpit unter Budget und Prüfen die Überschneidungen bei WLD ansehen. LONG und SHORT müssen getrennt bleiben. Unter Konten bei einem USDT-Journal Kosten ergänzen. Ein leeres Feld muss das Ergebnis offen lassen. Die Beträge gelten für den gesamten angezeigten Zeitraum. Nach dem Stichtag bleibt der private Depotmodus. Keine Uhrumstellung und keine Entsperrung für diesen Test.

**Rückmeldung** — Gerät, iOS-Version, Build, Ansicht, erwartetes und tatsächliches Verhalten nennen. Nur anonymisierte Testdaten und Aufnahmen. Keine Zugangsdaten, Wallet-IDs oder Depotwerte einreichen.

## Abnahmeprotokoll

- [ ] Commit, Prüfer, Xcode-Version, Zielgerät und iOS dokumentiert.
- [ ] Unsignierter Release-Build mit passender Bundle-ID und vollständigem Paket. Im Projekt stehen at.meridianachi.mobile, Version 1.0, Build 1. Registrierte ID und freie Buildnummer sind unbestätigt.
- [ ] Simulatorstart, Testprotokoll, sechs Budget- und vier WLD-Aufnahmen auf Lesbarkeit geprüft. Beim Wechsel in den Hintergrund verdeckt die App sensible Ansichten.
- [ ] Physisches Gerät mit autorisiertem Testzugang geprüft. Face ID, Sperren, erneutes Anmelden, schlechtes Netz, Sichtschutz und große Schrift geprüft. Gesperrte Bereiche nur mit künstlicher Testuhr im isolierten Test prüfen.
- [ ] Datenschutzangaben einschließlich lokaler Zeitmessung und externer Datenflüsse geprüft. Manifest-Prüfung allein reicht nicht aus.
- [ ] Vorhandenes Team, Signierung, App-Eintrag, Buildnummer und Testberechtigung unabhängig bestätigt.
- [ ] Separate Entscheidung von Christoph vor Signierung, Upload oder Verteilung protokolliert.

Offene Punkte bleiben offen, auch wenn lokale Prüfungen erfolgreich waren.
