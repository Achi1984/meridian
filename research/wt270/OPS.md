# WT261–270 · Vorbereitung des SOL-Dauerbetriebs

**Stand**  
Der Sammler bleibt ausgeschaltet. Dieses Paket enthält eine lokale Betriebsprüfung, eine Sicherung mit Integritätsprüfung und einen Wiederanlauftest für [WT240](../wt240/collector.py). Es installiert keine Dienste, Zeitpläne oder Alarmempfänger. Die Werkzeuge arbeiten ohne Börsenschlüssel. Die befristete Probe nutzte ausschließlich den öffentlichen Marktdatenstrom.

**Ergebnis der sechsminütigen Probe**  
[Messprotokoll](rehearsal.json). Die laufende Sicherung enthielt 120 Herzschläge. Nach Wiederherstellung kamen 210 weitere Herzschläge und eine reale SOL-Zwangsorder hinzu. Die Überwachung hat die absichtlich entstandene Lücke von 32,978 Sekunden erkannt. Der Warnstatus ist das erwartete Testergebnis. Es gab noch keine lückenlos beobachtete Viertelstunde. Die temporären Datenbanken wurden nach dem Test entfernt.

## Vor dem ersten Betrieb

Linux mit Python ab 3.11, für den Sammler zusätzlich websockets 16.0. Lokalen persistenten Speicher mit POSIX-Sperren und Hardlinks verwenden. Ein eigener Dienstnutzer braucht Schreibzugriff auf das Datenverzeichnis. Code und Interpreter bleiben schreibgeschützt. Für Sicherungen ein separates geschütztes Verzeichnis vorsehen. Keine Rohdaten, Betriebsprotokolle oder Datenbanken ins öffentliche Repository übernehmen.

Den Speicherbedarf zunächst im isolierten Probelauf messen. Die Aufzeichnung wächst selbst ohne Liquidationen durch die Markpreismeldungen. Das Wachstum der Hauptdatei und der WAL-Datei gemeinsam prüfen. Zeit für eine Sicherung und den zusätzlichen Platzbedarf beim Wiederherstellen einplanen. Die Reserve von 1 GiB ist eine einstellbare Betriebswarnung. Sie begrenzt die Schreibvorgänge des Sammlers nicht.

## Dienstvorlage für eine spätere Freigabe

Nur ein Konfigurationsbeispiel. Pfade und Konto müssen auf dem späteren Zielhost existieren. Der Dienst ist unabhängig von iOS, Paperbots und M19.183.

```ini
[Unit]
Description=Meridian SOL public recorder
After=network-online.target
Wants=network-online.target
StartLimitIntervalSec=600
StartLimitBurst=5

[Service]
Type=simple
User=meridian-sol
Group=meridian-sol
UMask=0077
StateDirectory=meridian-sol
StateDirectoryMode=0700
WorkingDirectory=/opt/meridian/research/wt240
ExecStart=/opt/meridian/venv/bin/python -B collector.py /var/lib/meridian-sol/live.db
Restart=on-failure
RestartSec=15
KillSignal=SIGINT
TimeoutStopSec=60
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
```

Der Sammler verwaltet seine WebSocket-Wiederverbindungen selbst. Nach wiederholtem Prozessabbruch zuerst Speicher, Uhrzeit, Schreibrechte und vorhandene Schreiber prüfen. Ein Neustart kann eine Aufzeichnungslücke nicht schließen. Die Syntaxprüfung mit systemd-analyze verify bestand lokal mit angepasstem Python-Pfad. Die Dienstvorlage wurde auf keinem Zielhost eingerichtet oder abgenommen.

## Zustandsprüfung

Aus dem Verzeichnis research/wt270 mit dem Dienstkonto prüfen. Die SQLite-Verbindung wird mit `mode=ro` und `query_only` geöffnet. Für eine laufende WAL-Datenbank kann SQLite Zugriff auf die gemeinsamen Hilfsdateien benötigen. Eine fehlende Quelldatenbank wird nicht angelegt.

```bash
python3 ops270.py health /var/lib/meridian-sol/live.db
```

| Rückgabe | Aussage |
|---|---|
| 0 | Die letzte Markpreismeldung ist höchstens 3 Sekunden alt. Der letzte abgeschlossene UTC-Viertelstundenbalken vor dieser Meldung und der Weg bis zur Meldung sind nach WT240 abgedeckt. Die eingestellte Speicherreserve ist vorhanden. |
| 1 | Mindestens ein Warnwert in `issues` erfordert Prüfung. |
| 2 | Bedienfehler, unlesbare Quelle, falsches Tabellenschema oder gescheiterte Dateioperation. |

Die Messwerte sind Unix-Millisekunden oder Zeitabstände in Millisekunden. `empty` bedeutet keine Herzschläge, `insufficient_history` noch keine ausreichende Anlaufzeit. Das kann bei frischem Start fast 30 Minuten dauern. `stale_or_future` erfordert eine Prüfung von Netzwerk, Prozess oder Uhr. `gap` meldet die erste rückwärts gefundene Unterbrechung im Prüffenster. Die Sitzung muss gleich bleiben und beide Uhren müssen zwischen aufeinanderfolgenden Meldungen jeweils um mehr als null und höchstens 3.000 ms fortschreiten. `low_space` bedeutet zu wenig freien Speicher. Die Reserve lässt sich mit `--reserve-bytes` festlegen.

Ein möglicher Prüftakt ist einmal pro Minute. Keine automatische Löschung, kein Neustart allein wegen einer historischen Lücke. Unabhängig vom Kurzstatus muss [recorded.py](../wt240/recorded.py) für jede spätere Studie das gesamte angeforderte Intervall prüfen. Ein intakter Markpreisstrom ist kein Beweis für vollständige Zwangsorderdaten.

## Sicherung ohne Schreibpause

Die SQLite-Backup-API liest einen konsistenten Stand einschließlich bestätigter WAL-Transaktionen. Ein gerade laufender Schreibvorgang kann erst in der nächsten Sicherung sichtbar werden. Für den Zielpfad sind Platz für die Kopie und zusätzlich die Reserve erforderlich. Der Prozess prüft die Tabellen und `integrity_check`, setzt restriktive Dateirechte und veröffentlicht die Kopie erst nach erfolgreicher Prüfung. Bestehende Ziele und zugehörige Hilfsdateien werden abgewiesen.

```bash
snapshot="/srv/meridian-backups/sol-$(date -u +%Y%m%dT%H%M%SZ).db"
python3 ops270.py backup /var/lib/meridian-sol/live.db "$snapshot"
```

Den ausgegebenen SHA-256-Wert mit Datum, Dateigröße und Zeilenzahlen separat gesichert aufbewahren. Die Prüfsumme entdeckt Änderungen relativ zum gespeicherten Wert. Einen unabhängigen Herkunftsnachweis liefert sie nicht. Die Sicherung unangetastet lassen und nie direkt als aktive Sammlerdatei öffnen. Ein täglicher Sicherungstakt hätte bei Ausfall der Hauptplatte einen möglichen Verlust von bis zu einem Tag seit der letzten erfolgreichen Sicherung. Takt und Aufbewahrung vor Aktivierung passend zum tolerierten Datenverlust festlegen. Beschädigte Stände und Originaldateien erhalten.

## Wiederherstellung und Abnahme

Für eine Wiederherstellungsprobe SHA-256 aus dem getrennten Nachweis verwenden und einen neuen, freien Zielpfad wählen. Die Probe niemals über die laufende Datei schreiben. Die Befehle setzen die Variablen `snapshot` und `sha256` voraus.

```bash
python3 ops270.py verify "$snapshot" "$sha256"
python3 ops270.py restore "$snapshot" /var/lib/meridian-sol/recovery-01.db "$sha256"
```

Ausgabe mit dem Sicherungsbeleg vergleichen. Erst nach fachlicher Freigabe und geordnetem Stopp des alten Schreibers eine geprüfte neue Datei als Dienstpfad verwenden. Anbruch des ersten vollständigen UTC-Balkens nach Wiederanlauf dokumentieren. Eine Meldelücke zwischen Sicherung und Neustart bleibt bestehen. Für die spätere Betriebsabnahme sind ein längerer realer Empfangstest mit mindestens einer SOL-Zwangsorder, ein erzwungener Verbindungsabbruch, eine Speicherwarnung, ein Neustart und eine Rücksicherung auf dem Zielhost offen.

## Lokale Prüfung

```bash
python3 -B -m unittest -v test_ops270
```

Acht Offline-Tests verwenden das tatsächliche WT240-Schema. Sie prüfen unter anderem eine laufende WAL-Datenbank, den Erhalt der Ereignisse bei Wiederherstellung, den Schutz vorhandener Dateien, eine beschädigte Sicherung, fehlende Meldungen, Zeitumkehr, Sitzungswechsel und Speicherknappheit. Die Prüfungen starten keinen Netzwerkdienst.
