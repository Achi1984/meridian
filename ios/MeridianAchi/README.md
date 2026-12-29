# Meridian Achi für iPhone

Erste native Beta mit SwiftUI, Swift Charts und iOS 17 als Mindestversion. Die App hat keine eingebettete Website. JavaScriptCore führt den lokal mitgelieferten Parser aus M1.6 aus. Netzwerkantworten werden als Daten übergeben. Keine externen Pakete, kein Browser, keine Handelsfunktionen.

## Weiterarbeiten ab Build 21

- **Stand ermitteln.** In der Version von `.github/workflows/achi-testflight.yml` auf main steht der freigegebene App-Verweis `APP_SHA`. Der native Quellcode liegt auf den iOS-Zweigen. Den aktuellen iOS-PR, seinen Zielzweig und die letzten Prüfungen mit diesem Verweis abgleichen. #3153 führt #3150 und die Depotänderungen aus #3155 im selben App-Stand fort. Bei einer Unterbrechung denselben PR und Lauf wieder öffnen.
- **Schnell prüfen.** Im Ordner `ios/MeridianAchi` startet `bash Release/check-fast.sh` den vollständigen lokalen Durchlauf. Er benötigt Swift 6 mit SwiftPM und plutil, Node.js mit structuredClone und Python 3. Unter Linux kann das bin-Verzeichnis der Swift-Installation dem PATH vorangestellt werden. Keine Anmeldung, Signatur oder Netzverbindung. Der Lauf prüft die Adapter, sieben Paketvarianten, das Projekt, die Swift-Syntax und portable XCTest-Fälle. Fehlende Tests lassen ihn fehlschlagen.
- **iOS prüfen.** Bei Codeänderungen zwischen iOS-Zweigen im öffentlichen Ursprungsrepository prüft „Achi native PR“ den Commit des PRs ohne Signierung. Ein neuer Commit ersetzt den älteren Prüflauf desselben PRs. Für einen reinen Dokumentationsstand genügen die vorherigen Ergebnisse am unveränderten Quellcode. Die lokale Prüfung kann SwiftUI nicht typprüfen. Dafür sind Xcode und der Simulator zuständig.
- **Intern verteilen.** Der geschützte manuelle Release-Ablauf auf main bleibt eigenständig. Upload, Zuordnung zur Testgruppe und Gerätetest jeweils anhand des tatsächlich erreichten Stands bestätigen. Ein erfolgreicher Prüf-PR verteilt keine App.

## Paperdiagnose im Tab Bots

Über **Strategie-Rangliste** sind zwei Ansichten erreichbar. Sämtliche Angaben betreffen modellierte, abgeschlossene Paper-Trades. Die Ansichten greifen weder in die Steuerung der Bots noch in das Forschungsfenster ein.

- Die Rangliste zeigt 7, 14, 28 oder 84 volle UTC-Tage nach Ausstiegskerze. 14 Tage sind voreingestellt. Richtungsbeiträge sind Prozentpunkte des gemeinsamen Startkapitals des jeweiligen Kontos. Nachträglich erfasste Buchungen werden gesondert ausgewiesen, sofern beide Erfassungsmerkmale eine eindeutige Einordnung erlauben.
- Ab sechs Abschlüssen werden bis zu fünf positive Trades mit dem höchsten Netto entfernt. Für Blöcke von sieben Tagen ab Fensterbeginn gelten dieselben Regeln ab sechs Blöcken mit Abschlüssen. Bei Gleichstand zählt zuerst der frühere Abschluss, danach die Journalreihenfolge. Der Gebührenstress zieht nur die Gebühren der verbleibenden Abschlüsse ein zweites Mal ab. Die Positionsgrößen bleiben unverändert. Das ist eine nachträgliche Sensitivitätsrechnung.
- **BTC-Ausstieg** benutzt alle abgeschlossenen Paare des gesonderten BTC-Short-Vergleichs seit 03.12.2026 15 Uhr UTC. Die Regel schließt bei einem Schlusskursgewinn von einem Anfangsrisiko zur folgenden Eröffnung die halbe Menge. Die App prüft die Kontrollseite gegen das Hauptjournal und rechnet beide Seiten mit den gemeldeten Ausführungspreisen, Gebühren und Funding nach. Nur auf beiden Seiten bestätigte Paare fließen ein. Eine unvollständige Paarmenge oder ein Widerspruch unterdrückt die Vergleichsansicht. Der normale Kontobericht bleibt erhalten.
- Die Spanne entsteht durch Weglassen jeweils eines vollständigen Paars. Differenzen innerhalb von 0,00000001 USDT zählen als gleich. Die Anzeige dient der Kontrolle laufender Modellrechnungen. Sie löst weder eine Auswahlentscheidung noch einen Auftrag aus.

## Betrieb

- Vorhandenes Meridian-Passwort zum Entsperren. Der Client sendet es ausschließlich an den festgelegten HTTPS-Lesezugang und akzeptiert keine Umleitung. Das Passwort wird nur auf Wunsch im gerätegebundenen Schlüsselbund mit Biometrie hinterlegt. Bei Verlust des Zugangs den gespeicherten Eintrag auf dem Startbildschirm löschen.
- Sitzung bis zu 15 Minuten. Ansichten werden bei Inaktivität verdeckt. Automatischer Abruf der Kernberichte etwa alle fünf Minuten bei offener App. Fehlgeschlagene Quellen werden beim nächsten Abruf erneut angefragt. Alle zehn Minuten, nach der Anmeldung und beim manuellen Ziehen wird die gesamte Liste geladen. Ältere Quellen bleiben mit ihrem ursprünglichen Datenstand sichtbar.
- Die Oberfläche zeigt Paper, Archiv, Demo, Marktbeobachtung und Vergleichsvarianten separat. Der V12-Vergleich gruppiert vergleichbare Paperkonten. Die BTC-Short-Kennzahl bezieht sich auf realisierte Abschlüsse. Die Kerzen sind Spotmarktpreise. Binance benötigt passende Stundenkurse und kann regional fehlen.
- Die Berichtsdaten stammen überwiegend aus öffentlich zugänglichen GitHub-Dateien. Die App-Anmeldung macht öffentliche Dateien nicht privat. Die Anzeige unter Alerts ist ein Abruf des Wächterberichts, ohne Push.
- Am 01.01.2027 00:00 UTC endet die alte Sitzung. Nach erneuter Anmeldung bleiben operative Berichte und Depot lesbar. Keine Änderung der Paperprozesse. Keine echten Zugangsdaten in Tests, Tickets oder Quellcode aufnehmen.

## Historische Ersteinrichtung für TestFlight

Für bestehende Builds gilt der Ablauf auf main in [docs/ios/TESTFLIGHT.md](https://github.com/Achi1984/meridian/blob/main/docs/ios/TESTFLIGHT.md).

1. Auf einem vorhandenen Mac mit aktuellem Xcode das Projekt MeridianAchi.xcodeproj öffnen. Mit bash Release/check-mac.sh zunächst ohne Signatur bauen und die XCTest-Tests laufen lassen. Das Skript installiert die App im Simulator und prüft den Start, bevor die Tests laufen. Es erzeugt anschließend einen unsignierten Release-Build für iOS.
2. Bestehende Apple-Developer-Mitgliedschaft und Rechte in App Store Connect prüfen. Keine Registrierung, Mitgliedschaft oder kostenpflichtige Rechenzeit ohne separate Freigabe. Die Bundle-ID at.meridianachi.mobile ist vorläufig. Verfügbarkeit und eindeutige App-ID vor der ersten Verteilung bestätigen.
3. Im App-Target unter Signing & Capabilities das autorisierte Team wählen. In App Store Connect den iOS-App-Eintrag mit derselben Bundle-ID und einer freien SKU anlegen. Vorschlag MERIDIAN-ACHI-IOS-01, Deutsch, Version 1.0, Build 1.
4. Zugriffsrechte, Datenschutzangaben, Serverprotokollierung und Exportfragen anhand des tatsächlichen Betriebs prüfen. Der Entwurf des Datenschutzmanifests berücksichtigt lokale Favoriten. Die Angaben sind vor Freigabe zu bestätigen.
5. In Xcode ein allgemeines iOS-Gerät wählen und Product → Archive ausführen. Alternativ mit bereits vorhandener Signatur bash Release/archive-local.sh und lokalen Variablen APPLE_TEAM_ID, BUNDLE_ID und BUILD_NUMBER. Das Skript lädt nichts hoch.
6. Im Organizer das Archiv validieren. Erst nach Freigabe über App Store Connect als interne TestFlight-Beta hochladen. Nach der Verarbeitung unter TestFlight eine interne Gruppe auswählen, berechtigten Tester hinzufügen und Build zuweisen. Einladung am iPhone in TestFlight öffnen. Kein öffentlicher Testlink.

## Prüfumfang

Anmeldung, falsches Passwort, Face ID, Hintergrundschutz und automatische Sperre testen. BTC und ETH wechseln. ALGO 240 suchen und als Favorit markieren. Ausfall einzelner Quellen prüfen. Bei fehlenden Kursen und ungeprüftem Funding auf die Hinweise achten. Verifizieren, dass kein Auftrag an eine Börse ausgelöst wird und kein laufendes Prüffenster offengelegt wird.

[Apple TestFlight](https://developer.apple.com/testflight/) · [Interne Tester](https://developer.apple.com/help/app-store-connect/test-a-beta-version/add-internal-testers/)

## Performance und V12-Vergleich

Die BTC-Short-Kurve beginnt bei 1.000 USDT und folgt den gemeldeten Nettoabschlüssen. Kosten werden nicht erneut abgezogen. Der maximale Rückgang bezieht sich nur auf diese Salden. Offene Positionen können zwischen Abschlüssen stärker schwanken. Fehlt bei mindestens einem Abschluss die Gebührenangabe, bleibt die Summe offen.

Die Rangliste vergleicht nur frische V12-Paperkonten mit gleicher Familie, gleichem Startkapital und identischen Start- und Beobachtungszeiten. Der Saldo muss bis auf weniger als einen Cent mit Startkapital plus Nettoergebnis übereinstimmen. Mindestens ein Abschluss, Daten jünger als 24 Stunden und mindestens zwei Konten je Gruppe sind erforderlich. Die Sortierung ist rein beschreibend. Die Kostenmodelle sind quellenabhängig. Es gibt keine automatische Auswahl oder Handelsfreigabe.

## Marktbarometer

Home und Märkte lesen v12-market126/barometer.json. Die vier Kriterien stammen aus V12.126. Der Tagesstand bezieht sich auf den letzten abgeschlossenen UTC-Tag. Die Anzeige markiert Berichte ab 30 Stunden seit Abruf oder 48 Stunden seit Kerzenschluss als veraltet. Ein fehlender oder fehlerhafter Bericht erzeugt kein neues Signal. Die App führt keine Orders aus.

## Zeiträume und Benachrichtigungen

BTC Short, BTC Long (Archiv) und WLD zeigen realisierte Kontostände ab Tages-, Wochen- oder Monatsbeginn in Wien bis zum letzten Datenstand oder seit Start. Die Woche beginnt am Montag. WLD nutzt die Zeit der Ausstiegskerze. Gebühren und Funding sind im Nettoergebnis enthalten. Ein positiver Fundingbetrag ist eine Gutschrift. MT nutzt tägliche Indexstände ab Basis 1.

WatchNotice bereitet einen neutralen Meldungstext für neue Wächteralarme vor. APNs, Benutzerfreigabe, Geräteanmeldung und Versand sind noch offen. Keine Schlüssel im Projekt.

## M2-D · Depot

Home zeigt den zuletzt verfügbaren Gesamtwert und eine getrennt beschriftete Archivkurve für 24 Stunden, sieben oder 30 Tage. Das Depot zeigt die Verteilung von Pionex, Ledger und OKX. Bei fehlenden Bewertungen entfällt die Summe. Ledger nutzt die manuell bestätigten Mengen, Binance-Spotkurse und USDT/USD von Coinbase. EUR wird aus USDT/EUR und USDT/USD zum Abrufzeitpunkt berechnet und auf die gesamte Archivkurve angewendet. Der Verlauf zeigt Wertveränderungen einschließlich möglicher Ein- und Auszahlungen. Die Pionex-Überwachung zeigt gemeldete Abstände unter 10 % und weist auf Lücken hin. Research liegt unter Bots.

Der entsperrte Client hält das Lesegeheimnis für die Sitzung im Arbeitsspeicher. Authentifizierte GETs sind auf dashboard und portfolio-history mit range=1w oder 1m am Meridian-Host begrenzt. Kurse werden ohne Zugangsdaten und ohne Übertragung der Bestandsliste abgerufen. Bei aktiver App erfolgt der Depotabruf etwa alle zwei Minuten. Sperren leert den App-Zustand. Für die Verteilung sind Geräteprüfung und Datenschutzprüfung einschließlich der Kursdienste offen.

## M2.2 · Interaktive Verläufe

Home und Pionex verwenden geprüfte Archivpunkte. Nur der bestätigte Pionex-Anteil tradingUsd wird dem Konto zugeordnet. Die Auswahl springt zum nächsten tatsächlich beobachteten Wert. Abstände zwischen Messungen sind grafisch verbunden. Wertänderungen können Transfers enthalten. Die Umrechnung verwendet den aktuellen Kurs für das gesamte Fenster.

Ledger und OKX teilen sich im Archiv eine Spot-Summe. Ihre separaten Kurven beginnen erst bei zwei unterschiedlichen Zeitstempeln der erfassten Historie. Ledger nutzt den Kursabruf und OKX den Kontostandzeitpunkt. Für Pionex gilt dieselbe Sitzungsansicht, wenn weniger als zwei Archivpunkte vorliegen. Ab M2.3 ist eine verschlüsselte lokale Historie verfügbar. Pionex-Details zeigen Markpreis und Liquidationspreis der gemeldeten Warnungen in der jeweiligen Kurswährung. Es gibt keine vollständige Positionsliste.

## M2.3 · Lokale Historie, Rendite und Pionex-Ampel

Nach erfolgreicher Anmeldung verwendet die App für das Archiv application/json. Nur die Anmeldung fordert das Bestätigungsformat an. Das Monatsfenster wird beim ersten Abruf der Sitzung geladen und mit dem Wochenfenster zusammengeführt. Bei gleichen Zeitstempeln hat die Woche Vorrang. Der Server kann Zeiträume auf 2200 Einträge begrenzen. Die App kennzeichnet verkürzte Zeiträume. Nur bei offener, entsperrter App entstehen lokale Messwerte. Für Ledger und OKX gibt es keine rückwirkende Aufteilung des Spotwerts.

Die App hält pro Zugang lokal bis zu 24000 Werte je Konto aus den letzten 30 Tagen. Beim Laden und Aktualisieren werden alte Werte aus der Ansicht entfernt, beim nächsten erfolgreichen Speichern auch aus der Datei. Die verschlüsselte Datei liegt in Application Support ohne Backup. Das Geräteschlüsselmaterial bleibt im Schlüsselbund. Ein anderer Lesezugang hat eine andere Datei. Vor dem Wechsel die lokalen Werte gegebenenfalls im Depot löschen. Die Sperre leert den Arbeitsspeicher. Es findet keine automatische Löschung der Dateien inaktiver Zugänge statt.

Nur das Gesamtdepot kann ein transferbereinigtes Ergebnis anzeigen. Für jeden verwendeten Punkt müssen kumulativer Geldfluss und angepasster Wert zusammenpassen. Die Schätzung nach Modified Dietz gewichtet Nettoänderungen ab dem ersten gemeldeten Zeitpunkt. Fehlende Zwischenbuchungen und zeitliche Lücken können die Schätzung beeinflussen. Sie bezieht sich auf das angezeigte Intervall, ohne Hochrechnung. EUR nutzt den aktuellen Kurs. Einzelkonten zeigen reine Wertänderungen.

Rot bedeutet eine gemeldete Unterschreitung der 10-Prozent-Schwelle. Gelb bedeutet unvollständige, leere oder veraltete Prüfung. Grün erfordert mindestens eine geprüfte Position und vollständige Abdeckung ohne Warnung.

Widget/AchiWidget.swift ist eine separate, typgeprüfte WidgetKit-Vorlage. Ohne Extension-Target und App Group liefert sie nur „In App prüfen“. Keine Kontowerte oder Zugangsdaten übertragen. Vor Aktivierung sind Target, gemeinsame Berechtigungen und ein Ablaufzeitpunkt für jeden Status sowie Tests auf einem physischen Gerät erforderlich.

## M2.4 · Paperbots und iPhone-Prüfung

Bots filtert nach offenen Positionen, Kurven und Favoriten. Die Detailseite aktualisiert sich mit dem jeweiligen Bericht. Die Trefferquote zählt ausschließlich positive Nettoabschlüsse geteilt durch alle Abschlüsse des gewählten Zeitraums, einschließlich Nullergebnissen. Der realisierte Drawdown berücksichtigt nur Abschlussstände. Offene WLD-Positionen zeigen die Modellzeit und gegebenenfalls die nachträgliche Erfassung. Der V12-Vergleich verwendet je Gruppe einen gemeinsamen Maßstab und eine mittige Nulllinie. Ein Antippen öffnet die Details.

Nach dem unsignierten Gerätebuild prüft bash Release/check-iphone.sh mit dem Pfad zur erzeugten MeridianAchi.app als Argument das iPhone-Paket einschließlich App-Icon, Datenschutzmanifest, Face-ID-Beschreibung und eingebettetem Katalog. Es werden weder Apple-Konten abgefragt noch Profile erstellt. Die Prüfung ersetzt keine Validierung in App Store Connect. Für einen Gerätetest vor der Forschungssperre mit Demo- oder freigegebenem Lesezugang Filter, Zeiträume, Sichtschutz und Datenstand am physischen Gerät prüfen.


## M2.5 · Trennung von Depot und Forschung

Ab 01.01.2027 00:00 UTC gilt der [rollierende Vertrag](../../research/rolling-2027/README.md). Der Client zeigt operative Berichte und ein unveränderliches V12-Archiv vom 29.12.2026. Überprüfte neue Ergebnisfreigaben liegen nicht vor. Die App ist kein Evaluator und nimmt keine externen Freigaben entgegen.

Nach dem Wechsel bleiben öffentliche Abrufe auf den gebündelten Katalog ohne Funding Spread Stage B und genau definierte BTC/ETH-Chartabfragen beschränkt. Keine Weitergabe privater Zugangsdaten. Die Prüfung setzt eine korrekte Geräteuhr voraus.

Die Tests verwenden eine isolierte synthetische Uhr, Testbeträge und fiktive Zeitstempel. Sie prüfen den Sitzungswechsel, die Netzwerkliste, die private Projektion und die Ablehnung nicht freigegebener Forschung an der UTC-Grenze. Auf einem Gerät sind nach der Anmeldung Face ID, Aktualisierung, Löschen des lokalen Verlaufs und Sichtschutz zu prüfen.

## M3.01–15 · Risikoübersicht und Empfangsprüfung

Home und Depot führen in die Risikoübersicht. Vor der UTC-Sperre ist sie zusätzlich über Alerts erreichbar. Bei offener App führt ein allgemeiner Hinweis direkt zur Warnung. Ausblenden, Lesen und fachliche Entwarnung sind getrennt. Es gibt keine Hintergrundaufgabe, Push-Registrierung, Gerätekennung oder zusätzliche Abfrage. Die bestehenden Aktualisierungsintervalle bleiben unverändert.

| Block | Im Entwurf enthalten | Offen |
|---|---|---|
| M3.01–05 | Pionex-Ampel, Gruppierung nach Symbol/Richtung/Typ, kleinster gemeldeter Abstand, Abdeckung, Bewertungsstand pro Konto | Authentifizierte Einzelpositions-IDs und weitere Liquidationsquellen |
| M3.06–10 | Vordergrundhinweis, Lesestatus, Eskalation, Filter, maximal 50 Änderungen in der Sitzung und anonyme Vorschau | Versand via APNs bleibt deaktiviert. Keine Garantie einer Warnung bei geschlossener App |
| M3.11–15 | Monotone Abrufdauer, getrennte Quellen- und Übernahmezeiten, Offline-Empfangsvertrag, Prüfung der Ereignisfolge und Zeitunsicherheit, UTC-Sperre | Kein Echtzeitdienst, keine echten Empfangsquittungen, keine Anbindung an Orders |

Nur Pionex liefert Liquidationshinweise. Die 10-%-Schwelle und das 30-Minuten-Fenster kommen aus dem bisherigen Adapter. Ein fehlender oder unvollständiger Datensatz kann eine frühere Warnung nicht aufheben. Abweichende Risikogruppen mit demselben Prüfzeitpunkt und rückläufige Prüfzeiten führen zur Sperre der neuen Anzeige bis zu einer neueren Prüfung. Der Lesestatus gilt pro Gruppe in dieser Sitzung. Ein kleinerer Abstand oder mehr Meldungen in der Gruppe machen sie erneut ungelesen. Sperren leert den Zustand. Kein dauerhafter Verlauf. Ledger und OKX zeigen hier nur die Verfügbarkeit einer Bewertung.

### Zeitnachweis im isolierten Test

ReceiptTrace.decodeOffline bewertet nur übergebene Testdaten. Schema 1 bindet ALGO-USDT-SWAP, Laufzeit 120 oder 240, Kerzengrenze bar in UTC-Millisekunden und vier events. Die Stufen 0 bis 3 haben in Reihenfolge die Quellen archive, reader, producer und receiver. Jedes Ereignis trägt dieselbe revision und die Uhrzeit ms mit symmetrischer uncertainty in Millisekunden. Doppelte identische Meldungen sind wirkungslos. Konflikte, unbekannte Rollen, Zeitüberschneidungen, fehlende Stufen und gesperrte Daten liefern keine Verzögerung. Es gibt weder eine reale Datenquelle noch einen Import in der Oberfläche. Der Test belegt keine Herkunft oder externe Uhrensynchronisation.

Der Messwert „Letzter Depotabruf“ umfasst das Laden und Aufbereiten des Depots auf dem iPhone. Die Signallatenz kann daraus nicht abgeleitet werden. Pionex-Prüfzeit und letzte Übernahme können sich bei Wiederholungen unterscheiden.

### Prüfung

Ab ios/MeridianAchi führt bash Release/check-risk.sh die isolierten Swift-Tests mit synthetischen Daten aus. Der Lauf prüft auch die Syntax der App-Dateien und das Projektformat. Für SwiftUI-Typprüfung und Simulator ist weiterhin der separate Xcode-Lauf nötig. Auf dem Gerät sind insbesondere Sichtschutz beim App-Wechsel, Ablauf der Sitzung bei offener Warnung, große Schrift und Navigation im Depotmodus zu prüfen. Die 32 Tests des M2.5-Builds sind kein Nachweis für den geänderten Build.

## Arbeitsbereiche · Entwurf vom 28.12.2026

Home zeigt die Grenzen aus [AGENTS.md](../../AGENTS.md#arbeitsbereiche). Die Terminprüfung für Innovation verarbeitet nur zwei lokale Datumswerte in UTC. Beginn frühestens 01.01.2027 und nach dem heutigen Zeitpunkt, ganze UTC-Kalendermonate, Ende exklusiv. Kein Speichern, keine Registrierung, kein Datenzugriff und kein automatischer Start. Die Vorschau prüft weder Neuheit noch tatsächliche Unabhängigkeit.

Gate trennt Depot und Bewertung von Berichtsabrufen. Die bisherigen Betriebsanzeigen im Dezember sind keine Entwicklungsdaten. Gate.developmentInput prüft Ereignis- und Kenntniszeit für künftige Entwicklungsimporte. Die App hat keinen solchen Import. Die lokalen Regeln ersetzen keine serverseitigen Zugriffsrechte. Eine Monatsgrenze ist kein Freigabenachweis.

## M3.16–M3.25 · Betrieb, Entwurf im PR #3053

- M3.16–18 · Automatik nur bei aktiver App und gültiger Sitzung. Prüfung im bestehenden Vordergrundtakt, mindestens 120 Sekunden zwischen automatischen Abrufstarts per Systemlaufzeit. Manuelles Aktualisieren bleibt möglich. Restzeit ist eine Untergrenze. Netz- und Quellverzögerungen bleiben möglich. Der Takt ist keine Garantie für neue Börsendaten.
- M3.19–20 · Pionex Futures Lite. Die vorhandene private Antwort muss walletObservedAt, erfolgreichen Sync, vollständige Pagination, verifizierte Kategorien, identityComplete und eindeutige Wallet-Zeilen mit expliziter dynamicMargin enthalten. Ohne diese Felder bleibt die Prüfung offen. Der tatsächliche Lieferumfang ist am Gerät noch zu belegen. Kein neuer Endpunkt.
- M3.21–22 · Vergleich nur innerhalb derselben Sitzung nach ID, Kategorie und Währung. Fehlende Werte sind unbekannt. Erstwert, neue Identität, Widerspruch oder Abstand ab 15 Minuten erfordern eine neue Basis. Eine gültige Null zählt. Angezeigt wird die letzte Gruppe von Änderungen mit Zeitpunkt. Zwischenstände können fehlen. Keine Ableitung von Liquidationspreisen. Der Vergleich bleibt vom Liquidationsbericht getrennt.
- M3.23–25 · Getrennte, zusammengefasste Vordergrundhinweise. WarningPreview prüft mit simuliertem Zustand die Voraussetzungen für einen neutralen lokalen Hinweis und unterdrückt Wiederholungen. localRequest erzeugt nur ein Objekt. Kein Aufruf im Betrieb, keine Registrierung, Berechtigungsabfrage, Zustellung, Hintergrundausführung oder APNs-Anbindung. Bei geschlossener App besteht keine Überwachung durch das iPhone.

Offline im App-Verzeichnis mit bash Release/check-risk.sh und node Release/check-margin.cjs prüfen. Keine echten Kontodaten verwenden. Vor Freigabe mit Xcode kompilieren, am Simulator die Sitzungsgrenze und Sichtschutz prüfen sowie auf dem Gerät die Feldverfügbarkeit bestätigen. Der Linux-Test deckt SwiftUI und UserNotifications nicht ab. Keine Änderung der Forschungssperre.

## M3.26–40 · Paper-Cockpit im Entwurf #3053

- M3.26–30 · Home und Bots öffnen dieselbe Ansicht. Suche nach Name oder Quelle. Bestehende Berichtszeilen aus Paper, V12, Server und Forward getrennt nach Quelle, Einheit und Stand. Demo, Vergleich, Forschung, Archiv und Portfolio bleiben draußen. Keine Addition virtueller Konten. Ergebnis aus dem Bericht kann offene Bewertungen enthalten. Nur abgeschlossene Trades bilden das realisierte Journal. Gebühren, Funding mit Vorzeichen und Slippage dienen der Aufschlüsselung, ohne erneuten Abzug. Kostenangabe meint mindestens eine gemeldete Kostenkennzahl oder durchgängige Gebühren im nichtleeren Journal. Kein Nachweis sämtlicher Handels-, Betriebs- und Steuerkosten.
- M3.31–35 · Tiefe zeigt feste ECO200-Werte vom 28.12.2026 aus Kosten200.csv, Zeilen static und paired für 120 und 240. Für static die Mediane von Briefstufen, Sofortkosten und Kosten bei verdoppelter Gebühr. Für paired die Summen aus Gebühren, Spread, Tiefenkosten und Funding geteilt durch die Zahl verfügbarer Paare. Modellannahme 1.000 USDT, 7 bp je Seite. Eine fehlende Beobachtung je Laufzeit. Kein Orderbuchabruf, keine bestätigten Fills, keine Verrechnung mit Bot-Ergebnissen.
- M3.36–40 · Heute reicht von Mitternacht Wien bis zum letzten Journalstand am selben Tag. Fehlende Journale bleiben offen. Prüfen weist auf Tagesverluste, Datenalter ab 24 Stunden, fehlende Abrufe und Kostenlücken hin. Anzeige in der App, ohne Zustellung oder Handel. Sichtschutz und Depotmodus sperren die Ansicht. Keine neue Strategie, kein Rückfluss in Entwicklung oder Auswahl.

Prüfung mit bash Release/check-risk.sh und node Release/check-margin.cjs. Zusätzlich in Xcode Navigation ab Home, Bots und Alerts, Sichtschutz, leere Berichte, Tageswechsel und Sperrzeitpunkt testen. Keine neuen Netzwerkquellen oder Hintergrunddienste.

## M3.41–60 · Gemeinsame Belastung, Wirtschaftlichkeit und iPhone-Prüfung

- M3.41–45 · Im Paper-Cockpit unter Budget ist 10.000 USDT ein editierbarer Rechenwert. Kein voreingestelltes Verlustlimit. Ein oder fünf Prozent parallele Gegenbewegung auf das Bruttonominal. ECO140 referenziert die Spitze von 22.777,43 USDT im Auszug mit 21 Konten. Alternativ je ausgewählter USDT-Berichtszeile das hypothetische Nominal eintragen. Auswahl ohne gültige Werte oder mit weggefallenen Zeilen liefert keine Berechnung. Keine dauerhafte Speicherung, Marginberechnung, Saldierung oder Orderbegrenzung. Doppelbelegungen selbst prüfen.
- M3.46–50 · Unter Konten zeigt Wirtschaftlichkeit die positiven und negativen Abschlüsse, das Mittel, den schwächsten Abschluss, den Saldo ohne größten positiven Trade und die Sensitivität auf eine weitere Gebühr in gemeldeter Höhe. Kein erneuter Backtest. Die Verlustgruppe ECO153 ist eine feste Betriebsbeobachtung. Keine Addition mit heutigen Ergebnissen.
- M3.51–55 · Marktphase kombiniert den bestehenden Tagesbericht mit Angaben zur Journalabdeckung. Fehlende, alte oder zeitlich unplausible Daten liefern keine aktuelle Phase. Keine automatische Maßnahme. Die Forschungsgrenze und alle Authentisierungsregeln bleiben bestehen.
- M3.56–60 · Offline-Logik mit bash Release/check-risk.sh und node Release/check-margin.cjs. Auf macOS mit vorhandenem Xcode, Python 3 und iPhone-Simulator ab iOS 17 führt bash Release/check-mac.sh einen separaten Simulatorlauf aus. Er erstellt und entfernt nur den eigenen temporären Simulator. Der ausgegebene Ordner enthält Startbild, Testprotokoll und Tests.xcresult mit Budgetbildern für 320, 375 und 430 Punkte in zwei Schriftgrößen. Keine Signierung oder Veröffentlichung.

### Abnahme offen

1. Debug-Build, Start, XCTest inklusive IPhoneBudgetAcceptance und unsignierten Release-Build belegen. Startbild und sechs Anhänge auf abgeschnittene Beträge und überlagerte Texte prüfen.
2. Auf einem Testgerät mit synthetischen Konten Budget, Verlustübersicht und Marktphase öffnen. Auswahl ändern, leeren Wert, 0, Dezimalkomma und verschwindende Quellen prüfen. Mehrfach gemeldete Konten nicht doppelt auswählen.
3. Hintergrund, Sperren, erneute Anmeldung, Sichtschutz und Zeitgrenze mit Testuhr prüfen. Keine echten Zugangsdaten in Aufnahmen. Abnahme durch unabhängigen Prüfer mit Commit und Gerät dokumentieren. Eine bestandene Linux-Prüfung reicht hierfür nicht aus.

## M3.61–80 · Abnahmevorbereitung im Entwurf #3053

- M3.61–65 · [Interner Testtext und Abnahmeprotokoll](Release/TestFlight-DE.md). python3 Release/preflight.py kontrolliert Projektmerkmale und erzeugt lokale SHA-256-Prüfsummen. python3 Release/check-package-fixtures.py prüft das Paketskript mit künstlichen Fällen. bash Release/check-mac.sh prüft jetzt auch das unsignierte Release-Paket und verlangt die drei iPhone-Abnahmetests. Die Offline-Prüfung bestätigt weder Apple-Konto noch Gerätefunktion.
- M3.66–70 · Budget und Prüfen zeigen ausschließlich gleichzeitige WLD-Paperpositionen derselben Richtung aus dem gleichen, weniger als 30 Minuten alten Bericht. Gleiche Einstiegszeit ist ein zusätzlicher Hinweis. Andere Quellen bleiben unzugeordnet. Nachgeholte und unvollständige Einträge sowie fehlgeschlagene Abrufe liefern keine Entwarnung. Keine automatische Addition ins Risikobudget.
- M3.71–75 · Konten → Wirtschaftlichkeit. Eingaben für Hosting, Daten, KI und sonstige Kosten als Anteil pro Bot für den gesamten Journalzeitraum in USDT. Leere Felder sind unbekannt. Die Rechnung verwendet realisiertes Netto und zieht ausschließlich diese zusätzlichen Kosten ab. Eingaben sind flüchtig und werden bei geändertem Berichtszeitstempel verworfen. Keine Steuern, keine automatische Kostenverteilung, kein kontoübergreifender Saldo.
- M3.76–80 · Release/alarm-preview.cjs ist ein isoliertes Node-Modul für einen künftigen Server. node Release/check-alarm.cjs prüft ausschließlich synthetische Fakten. Pro privatem Konto eigener Zustand mit UTC-Millisekunden, Vollständigkeit und Zählern für kritische Fälle und Überschneidungen. Steigende Zähler erzeugen einen neutralen Entwurf. Keine Paperdaten, dauerhafte Speicherung, tatsächliche Zustellung oder Kopplung an Bots. Weder produktive Identitätsprüfung noch dauerhafte Wiederanlaufsicherheit belegt. Keine Änderung der 2027-Sperre.
