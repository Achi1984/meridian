# M19.183 · Prüfstand vom 27.12.2026

**LOCKED.** Keine Betriebsabnahme. [Zehn Eingaben](sources.csv) bleiben gesperrt. Der [eingefrorene Stand](../freeze-183/README.md) bleibt maßgeblich. Alle folgenden Vorschläge betreffen nur die technische Prüfung.

## Quellen vor der Auswahl

- Für SPY, QQQ und GLD ist [Alpaca Auctions](https://docs.alpaca.markets/us/reference/stockauctions-1) ein Kandidat. Vor einer Festlegung je Instrument Primärbörse, Eröffnungs- und Schlussauktion, Vollständigkeit aller Seiten, Feiertage und verkürzte Sitzungen belegen. Fehlt eine passende Auktion, keine beliebige erste oder letzte Transaktion einsetzen.
- [Alpaca Corporate Actions](https://docs.alpaca.markets/us/reference/corporateactions-1) weist auf Verzögerungen hin. Mit Emittentenangaben abgleichen. Ankündigung, Ex-Tag, Anspruch, Splitwirksamkeit und Zahlung getrennt erfassen. Ausschüttung erst bei tatsächlicher Verfügbarkeit als Bargeld behandeln. Keine Kombination von ausschüttungsbereinigtem Kurs und erneuter Gutschrift. Spätere Korrekturen dürfen frühere Datenstände nicht überschreiben.
- Bei [Kraken](https://docs.kraken.com/exchange/guides/general/historical-data) laufende Kerzen ausschließen. Für OKX und Binance fehlen weiterhin Belege pro Datenbereich für Instrument, Einheit, zeitliche Verfügbarkeit, Vollständigkeit und Revisionen.
- Für alle Quellen müssen Nutzungsrecht, private Archivierung, Zeitstempel und Kostenfreiheit im vorhandenen Zugang belegt sein. Eine API-Beschreibung genügt dafür nicht.

## Prüfumfang

Die [Anleitung](README.md) führt durch die lokale Probe. 30 Tests mit künstlichen Eingaben. availability.py prüft Zeitbedingungen für Auktionen, Bargeld und Stundenumrechnung am künstlichen Testtag. Die Stunde ist eine Testgrenze. Die Funktion verarbeitet keine Anbieterantworten und ersetzt keinen Nachweis über den damaligen Kenntnisstand.

custody.py legt zwei temporäre Dateien an, entfernt die erste, erkennt den Ausfall und stellt sie wieder her. Die Gegenprobe weist symbolische Links, Hardlinks, geänderten Inhalt und eine mitgeänderte Quittung zurück. Die Referenzprüfsumme gilt nur für das feste Testobjekt. Der Statuskanal liefert vier Felder. Der Prüfprozess kann die Dateien lesen. Alle Prozesse laufen unter derselben Benutzerkennung auf demselben Speicher. Wer diese Kennung kontrolliert, kann die Rollen umgehen.

Vor der Abnahme mit getrennten Konten und Testobjekten nachweisen, dass nur der Datenhalter anlegen darf, niemand bestehende Objekte verändern kann und die Überwachung ausschließlich Status lesen kann. Wiederherstellung aus unabhängigem Speicher gegen ein separat geschütztes Manifest prüfen. Ein fehlender Nachweis bleibt offen. Der [Zeitplan](README.md) erteilt keine Freigabe.

## Aufträge zum Kopieren

### Claude · Quellenprüfung

> Prüfe in Achi1984/meridian auf audit/observation-183-custody-20261227 die zehn Zeilen in docs/observation-183/sources.csv gegen die eingefrorenen Eingaben und öffentliche Anbieterdokumentation. Liefere je Zeile Beleglink, Feld, Einheit, Zeit des Ereignisses und der Verfügbarkeit, Korrekturen, Rechte, Kosten und Urteil. Untersuche besonders verspätete ETF-Ausschüttungen, Splits, fehlende Auktionen und offene Kerzen. Verwende eigene synthetische Gegenbeispiele. Nur Bericht, keine Marktdaten oder Schlüssel abrufen, keine Kosten, Änderungen oder Aktivierungen. M19.183 und Bots unverändert, 2027 gesperrt.

### Copilot · Speichertrennung

> Entwirf für Achi1984/meridian auf audit/observation-183-custody-20261227 ein isoliertes Testkonzept für Datenhalter, Statusleser, Entwickler und spätere Auswerter unter getrennten Benutzerkennungen. Liefere eine Rechtematrix und reproduzierbare Negativtests für Direktzugriff, Überschreiben, Löschen, Links, manipulierte Quittung, Ausfall und Wiederherstellung mit extern verankertem Manifest. Kennzeichne simulierte und tatsächlich geprüfte Rechte getrennt. Nur lokale künstliche Testobjekte, keine Änderungen an Servern, Rechten, Bots, M19.183 oder Workflows, keine Kosten, keine Aktivierung oder Merges. 2027 gesperrt.

### Codex · unabhängige Abnahme

> Vergleiche beide Prüfberichte mit dem eingefrorenen Stand. Prüfe neue Gegenbeispiele mit eigenem Code ab künstlichen Rohmeldungen. Weise jede Abweichung mit Eingabe, Soll, Ist und Commit aus. Keine Selbstabnahme eigener Komponenten. Fehlende Berichte und unbewiesene Rechte bleiben offen. Nur offline, keine Kosten, keine Änderungen an Bots oder M19.183, keine Aktivierung, 2027 gesperrt. Lege Christoph eine Entscheidungsvorlage vor.
