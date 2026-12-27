# M19.183 · Vorbereitung der unabhängigen Beobachtung

[Technische Nachweise und langfristige Messbarkeit](EVIDENCE.md)

[Aktuelle Freigabematrix und statistische Gegenprüfung](MATRIX.md)

**Gesperrt.** Stand 27.12.2026. Technische Probe im Arbeitsspeicher und mit temporären Testdateien. Siehe [Quellen, Rollenprobe und Prüfaufträge](NEXT.md). [Eingefrorene Regeln](../freeze-183/README.md) und [historischer Prüfbericht](../verification-183/README.md) bleiben unverändert. Dieses Paket hat keine Netzwerkschnittstelle, keine Zugangsdaten, keinen Zeitplan und keine Verbindung zu Bots. Eine Freigabe durch eine Umgebungsvariable, einen Parameter oder das Kalenderdatum ist ausgeschlossen.

## Probelauf

Im Ordner mit Python 3.11 oder neuer und Standardbibliothek ausführen.

```sh
sha256sum -c SHA256SUMS
python3 -B -m unittest -q
python3 -B blind.py
python3 -B custody.py
```

Der Probetag 01.01.2000 UTC enthält 408 künstliche Meldungen in drei Rastern. Nur der feste Testwert SYNTHETIC wird akzeptiert. Der Prozess verwirft Korrekturen mit rückläufiger oder identischer Versionszeit, protokolliert gültige Revisionen zusätzlich und ermittelt den zum Stichtag gespeicherten Stand. Eine verspätete Erstmeldung bleibt verspätet. Die Frist von fünf Sekunden dient nur dem Test und ist keine operative Annahme. Der Abschluss verlangt lückenlose Raster, passende Prüfsummen und pünktliche Erstmeldungen. Danach sperrt SQLite Schreiboperationen bis zur Löschung der Testdaten beim Schließen. Die vier Statusfelder geben weder Marktdaten noch Anzahlen, Handelsereignisse oder Erträge aus.

Die Prüfsummenkette und SQLite sind lokale Funktionstests. Ein Benutzer mit Prozesszugriff könnte sie verändern. Es wurden keine Serverrechte eingerichtet oder externe Speichersperren behauptet.

## Vor einer gesonderten Freigabe offen

1. [Zehn Datenbereiche](sources.csv) anhand der eingefrorenen Eingaben abnehmen. Anbieter, Instrumentkennung, Handelskalender, Zeitzone, Gebühren, Funding, Slippage-Modell, Korrekturen, Rechte und Kosten schriftlich binden. ETF-Quelle einschließlich Ausschüttungen und Splits noch offen. Keine rückwirkend adjustierten Kurse zum damaligen Informationsstand annehmen.
2. Je Eingabe Quellereignis, Ende des Beobachtungsintervalls, veröffentlichte Zeit mit Beleg, tatsächlichen Empfang und dauerhafte Speicherung separat in UTC dokumentieren. Rohantwort, Anfrageparameter ohne Geheimnisse, Sequenznummer, Version, Vorgängerhash, Quell- und Empfangsbeleg sowie Uhrabweichung privat bewahren. Erst nach vollständigem Eingang verwenden. Fehlt der Veröffentlichungsnachweis, den Status als unbekannt kennzeichnen. Keine Gleichsetzung mit der Kerzenzeit. Revidierte Inhalte dürfen frühere Entscheidungen nicht ersetzen.
3. Je Quelle und Datenart Frist und Umgang mit Ausfällen vorab festlegen. Kalenderschließungen getrennt von Ausfällen behandeln. Ereignisquellen wie Funding und Ausschüttungen über amtliche Zeitpläne bzw. Anbieterbestätigungen kontrollieren. Fehlende Daten nie automatisch als Null oder als ausgebliebenes Signal interpretieren.
4. Zugriffstrennung mit separaten Identitäten und eigenem Speicher nachweisen. Nur der Datenhalter darf neue private Objekte anlegen. Überschreiben und Löschen sperren. Tagesmanifest außerhalb desselben Schreibkontos verankern. Die technische Kontrolle erhält nur einen getrennten Statusbericht. Entwickler, Bots und GitHub-Agenten erhalten keinen Rohdatenzugriff. Beide unabhängigen Auswerter erhalten erst zum einzigen Auswertungstermin eine identische schreibgeschützte Kopie. Ablehnungen und Wiederherstellung vorab mit künstlichen Objekten testen. Ohne diesen Nachweis keine betriebliche Abnahme.
5. Christoph entscheidet separat über einen genau benannten Stand. Der vorliegende Prototyp bleibt selbst bei Zustimmung gesperrt. Kein vorzeitiges Sammeln, kein Nachholen verpasster Tage. Ohne vollständigen Vorlauf kein planmäßiger Jahresversuch.

## Zeitplan unter Freigabevorbehalt

01.–28.01.2027 UTC nur Vorlauf, anschließend bis 31.12.2027 UTC nur vollständige Geschäfte. Am 02.01., 15.02. und 16.06. ausschließlich technische Prüfungen ohne Ergebniszugriff. Einzige Auswertung am 15.02.2028 um 18 Uhr Wien. Rein beschreibende Beobachtung. Keine Entwicklung oder Parameterwahl mit Beobachtungsdaten. Bei Einsicht, Regeländerung oder irreparabler Lücke ungültig. Keine Verlängerung und keine Orderfreigabe.
