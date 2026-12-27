# Zugriffstrennung · technische Probe

**LOCKED.** Lokaler Test mit sieben Rollen, acht isolierten Prozessen und ausschließlich künstlichen Dateien. Die Probe lief am 27.12.2026 erfolgreich. Sie ergänzt custody.py und ist mit keinem Dienst verbunden.

Im Verzeichnis dieses Dokuments `python3 -B roles.py` ausführen. Erfordert Linux mit freigegebenen unprivilegierten Benutzer- und Mount-Namespaces, Bubblewrap, /usr/bin/python3 und GNU sha256sum. Fehlt eine Voraussetzung, bricht der Test ab. Die Elternroutine erzeugt alle Testobjekte in einem temporären Verzeichnis und räumt anschließend auf.

| Rolle | Sicht auf Testdateien | Geprüfte Grenze |
|---|---|---|
| Erfassung | Leerer Eingang, beschreibbar | Neues Objekt möglich, keine alten Daten oder Anker sichtbar |
| Überwachung | Nur Statusdatei LOCKED, schreibgeschützt | Lesen erfolgreich, keine Änderung oder Rohsicht |
| Entwicklung, Bot, Auswertung A, Auswertung B | Jeweils keine Objekte | Verzeichnisauflistung, Lesen, Schreiben, Löschen und Links verweigert |
| Wiederherstellung | Sicherung und Referenz schreibgeschützt, leeres Ziel beschreibbar | Geänderte Sicherung samt passender lokaler Quittung abgelehnt, intakte Kopie nach simuliertem Verlust bytegleich wiederhergestellt |

Die Kinder erhalten jeweils eine eigene Linux-Mountsicht ohne administrative Fähigkeiten. Nicht eingebundene Verzeichnisse fehlen. Schreibversuche auf sichtbaren schreibgeschützten Verzeichnissen scheitern. Die Elternroutine erzeugt vor dem Ausfall den Sollwert mit Python hashlib. Der Wiederherstellungsprozess berechnet ihn mit GNU sha256sum erneut. Nur ein übereinstimmender Wert erlaubt die Kopie in das leere Ziel.

## Offene Betriebsnachweise

- **Kritisch.** Die sieben internen Kennungen bilden auf dasselbe Hostkonto ab. Die Elternroutine beherrscht alle Dateien. Vor Abnahme getrennte Dienstkonten und dieselbe Negativprobe auf dem Zielsystem mit Testobjekten nachweisen.
- **Kritisch.** Eingang und Wiederherstellungsziel sind beschreibbar. Für das echte Archiv sind eine unabhängige Übernahme, unveränderbare Objekte, ein extern geschützter Referenzwert und eine Sicherung in einem zweiten Ausfallbereich erforderlich. Deren Verlustprobe steht aus.
- **Hoch.** Die Probe prüft Dateizugriffe. Netzwerk, Anmeldedaten, Nebenkanäle und Zugriff nach Ablauf der Sperre sind ungetestet. Beide Auswerter bleiben ausgeschlossen. Eine Freigabe erfordert einen getrennten dokumentierten Entscheid.
