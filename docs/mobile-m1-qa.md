# Mobile M1 – iPhone-QA

## Rahmen und Vorbereitung

- Prüfobjekt ist ausschließlich `mobile-m1/index.html` aus dem separat
  bereitgestellten Entwurf `design/mobile-m1-iphone-1227`. Für A, B und C
  denselben Ablauf jeweils einzeln wiederholen und Entwurf sowie Commit notieren.
  Fehlt die Datei oder ist ein Entwurf nicht erreichbar, diesen als **blockiert**
  statt als bestanden eintragen. Keine anderen Dashboards als Ersatz verwenden.
- Nur lokale Demo-Daten verwenden. Keine Bots, Konten, Workflows, bestehenden
  Server oder Daten verändern; keine Zugangsdaten eingeben und keine Live-Dienste
  kontaktieren. **2027 bleibt gesperrt**: nicht entsperren, aktivieren oder
  umgehen. Eine möglicherweise live wirksame Aktion nicht auslösen, sondern
  Prüfung abbrechen und als Fehler dokumentieren.
- Vor dem ersten Öffnen die Dateien des Entwurfs auf externe URLs, Requests und
  eingebettete Ressourcen prüfen. Ist ein Live-Zugriff möglich oder unklar, den
  Test erst nach Absicherung gegen externe Verbindungen beginnen. Fehlende
  Ressourcen nicht aus dem Internet nachladen.

Für den Desktop-Layouttest im Verzeichnis des bereitgestellten Entwurfs einen
temporären lokalen Dateiserver starten:

```sh
python3 -m http.server 8765 --bind 127.0.0.1
```

In den Browser-Entwicklertools Netzwerk-Logging vor dem Aufruf aktivieren,
„Preserve log“ einschalten und externe Verbindungen blockieren. Dann
`http://127.0.0.1:8765/mobile-m1/index.html` öffnen. Ausschließlich
Loopback-Anfragen sind erlaubt; bei externen Anfragen Test abbrechen und
protokollieren. Danach den Server mit `Ctrl+C` beenden. Dies verändert keinen
bestehenden Server.

Für echte iPhone-Prüfungen die gleichen lokalen Dateien über ein isoliertes
WLAN **ohne Internet-Uplink** und ohne Verbindung zu bestehenden Diensten
bereitstellen. Den temporären Dateiserver nur an die lokale Adresse des
Testrechners binden, auf dem iPhone die entsprechende lokale URL öffnen und
nach Abschluss beenden. Falls diese Isolation nicht nachweisbar ist, die
Geräteprüfung als **blockiert** markieren; keine öffentliche URL verwenden.
Simulator oder Desktop-Emulation ersetzt weder echtes VoiceOver noch den
Safe-Area-Test am Gerät.

## Layout und Bedienung: 375, 393 und 430 CSS-px

In den Entwicklertools die responsive Geräteansicht öffnen, 100 % Browser-Zoom
einstellen und nacheinander **375**, **393** und **430 CSS-px** Breite bei
Hochformat-Höhe einstellen. `window.innerWidth` in der Konsole prüfen und den
Wert notieren. Für jede Breite und jeden verfügbaren Entwurf:

1. Seite neu laden, von oben bis unten scrollen und zurückkehren. Erwartung:
   Texte und Werte sind lesbar, nichts überlappt oder wird abgeschnitten; die
   Seite verursacht kein unbeabsichtigtes horizontales Scrollen.
2. Alle sichtbaren Navigationselemente und rein lokalen Demo-Bedienelemente
   nacheinander antippen; jeden erreichbaren Zustand und den Rückweg prüfen.
   Erwartung: Das richtige Element reagiert, Zustand und Beschriftung sind
   erkennbar, Bedienelemente bleiben erreichbar. Falls vorhanden, Dialoge öffnen
   und schließen; danach ist der Ausgangszustand wieder bedienbar.
3. Anfang und Ende jedes scrollbaren Bereichs prüfen, insbesondere bei festen
   Kopf- oder Fußleisten. Erwartung: Auch der letzte Inhalt und alle Aktionen
   sind sichtbar und nicht durch Leisten verdeckt.
4. Bei sichtbaren Auswahlmöglichkeiten für A/B/C jeden Entwurf separat prüfen;
   existiert keine Auswahl, die separat bereitgestellten Entwürfe verwenden.
   Screenshots vom Anfang und Ende sowie von Fehlern aufnehmen.

## Safe Areas am iPhone

Auf einem iPhone mit Notch oder Dynamic Island und Home-Indikator die lokale
Seite in Safari öffnen. Gerätemodell, iOS-Version und Ausrichtung notieren.

1. Im Hochformat oben und unten prüfen, dann bis zum Seitenende scrollen.
   Erwartung: Text und berührbare Elemente liegen nicht unter Statusbereich,
   Aussparung, Home-Indikator oder Safari-Leisten; der letzte Inhalt ist
   vollständig erreichbar.
2. Ins Querformat drehen und beide Seitenränder sowie Kopf und Fuß prüfen;
   zurück ins Hochformat drehen. Erwartung: Nichts liegt unter Aussparung oder
   abgerundeten Ecken, und Navigation und Inhalt bleiben bedienbar.
3. Safari-Leisten durch Scrollen ein- und ausblenden und erneut Anfang und Ende
   prüfen. Erwartung: Keine Bedienelemente verschwinden oder werden verdeckt.

## VoiceOver am iPhone

Unter **Einstellungen → Bedienungshilfen → VoiceOver** aktivieren. Auf der
lokalen Seite je Entwurf:

1. Mit einem Finger nach rechts durch alle Elemente wischen, bis das Seitenende
   erreicht ist; anschließend nach links zurück. Erwartung: sinnvolle Reihenfolge,
   verständliche Namen und Rollen, keine unsichtbaren oder doppelten Ziele.
2. Jedes sichere Demo-Bedienelement fokussieren und doppeltippen. Erwartung:
   Die passende Aktion wird ausgelöst und geänderter Zustand ist angesagt oder
   beim erneuten Fokussieren erkennbar.
3. Falls Dialoge vorhanden sind: öffnen, Inhalt und Schließen per VoiceOver
   erreichen, schließen und den Fokus prüfen. Erwartung: Fokus bleibt sinnvoll
   im Dialog und kehrt anschließend zum auslösenden Element zurück.
4. Gesperrte 2027-Funktion nur fokussieren, **nicht aktivieren**. Erwartung:
   Name und gesperrter bzw. nicht verfügbarer Zustand sind verständlich.

VoiceOver danach wieder ausschalten. Nicht vorhandene Komponenten als „nicht
vorhanden“, nicht als bestanden erfassen.

## Offline-Demo

1. Vor dem Laden sicherstellen, dass nur der lokale Dateiserver erreichbar ist
   und externe Verbindungen blockiert sind. Netzwerkprotokoll leeren, Seite
   lokal laden und alle sicheren Demo-Zustände wie oben durchlaufen.
2. Erwartung: Demo-Inhalte sind als Demo erkennbar und ohne Live-Daten nutzbar;
   keine externen Requests oder fehlenden für die Bedienung nötigen Ressourcen.
   Ein externer Request ist auch dann ein Fehler, wenn er blockiert wurde.
3. Bei weiterhin blockiertem Internet die lokale Seite neu laden und die
   sicheren Demo-Zustände erneut prüfen. Notieren, ob sie erneut funktionieren.
   Dies belegt **nicht**, dass die Seite ohne lokalen Dateiserver oder nach
   einem Kaltstart aus einem Cache verfügbar ist; solche Fähigkeiten nur bei
   ausdrücklicher Bereitstellung separat prüfen.

## Ergebnis je Entwurf und Breite

Für jeden Lauf festhalten: Entwurf A/B/C, Commit, Datum, Breite, Browser bzw.
Gerät und iOS-Version; Layout, Safe Areas, VoiceOver und Offline-Demo jeweils
mit **bestanden / fehlgeschlagen / blockiert / nicht vorhanden** bewerten.
Bei Fehlern Schritte, erwartetes und tatsächliches Ergebnis sowie Screenshot
oder VoiceOver-Ansage notieren. Geräteprüfungen nicht aus einer Emulation
ableiten; nicht ausgeführte Prüfungen bleiben blockiert.
