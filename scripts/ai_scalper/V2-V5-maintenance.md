> Überholt. Für den gemeinsamen Dienst gilt die [Wartungsanleitung für den Gesamtbestand](legacy-maintenance.md). Den alten Einzelstart unten nicht parallel ausführen.

# V2–V5 im Wartungsfenster aktivieren

Stand 20.12.2026. Nur vorbereitet. Das Speichern der Startkonfiguration startet den gemeinsamen Container neu. Erst im ausdrücklich freigegebenen Wartungsfenster durchführen. Kein GitHub-Deployment nötig. Die bisherige stündliche Kontrolle bleibt bis zur erfolgreichen Abnahme aktiv.

## Vor dem Neustart

- Dienst meridian-ai-scalper, ein Container, persistentes Volume /data. Derzeit Default configuration und Image-Start python -Bu worker.py in /app. Bei abweichendem Image, Startbefehl oder Benutzer neu prüfen.
- Prüfsummen im Verzeichnis /data/maker-v2-v5-20261220 mit sha256sum abgleichen. start.json muss after 1797800166 enthalten. Werte von checkpoint.json für base.start, base.asof und alle vier Konten sichern und mit status.json vergleichen. Den aktuellen Stand der Altbots festhalten.
- Der gemeinsame Worker erzeugt einige ältere Strategien beim Start im Arbeitsspeicher neu. Offene Positionen und ihren Zustand prüfen. Bei drohendem Verlust ohne gesicherte Wiederherstellung das Fenster verschieben.
- Der bisherige separate V3 startet mit Tick 1797758734. Vorher mit einem Nur-Lese-Zugriff auf /data/scalper-v1/ledger.sqlite prüfen, ob dieser Tick und die anschließende Historie bis zum aktuellen Stand noch verfügbar sind. Der Tick kann ab 21.12.2026 gegen 10:25 Uhr Wien aus dem 24-Stunden-Fenster fallen. Ohne vollständige Wiederherstellungsmöglichkeit nicht umstellen. Den Startzeitpunkt keinesfalls vorrücken. Keine alten Konten überschreiben.

```text
f60a742f3eb61c5a233b46165ef087916f2e502f13cbc01e6fe209146a524c59  watch.py
6a93230dd525bf92757a4186decc4d97092119bd99bb4b24523c6b5e5bd9df6e  resume.py
67f2edb02be154a6655bcc142c7c16e8debf26b123df0b4a91b42fd875f131c0  compare.py
```

## Northflank CMD override

Custom command & entrypoint wählen. Entrypoint auf `/bin/sh -c` setzen. Command als **ein** Argument mit den äußeren Anführungszeichen eintragen und die Vorschau vor dem Speichern kontrollieren.

```text
"/usr/bin/setpriv --reuid=10001 --regid=10001 --clear-groups /usr/bin/env -i PATH=/usr/local/bin:/usr/bin:/bin /usr/local/bin/python -Bu /data/maker-v2-v5-20261220/watch.py & exec python -Bu worker.py"
```

Der Hauptprozess behält seine Umgebung und sein Arbeitsverzeichnis. Nur die zusätzliche Überwachung läuft mit bereinigter Umgebung als UID/GID 10001. Der erste Versuch erfolgt sofort, danach alle 30 Sekunden. Fehlen Daten, die Sperre oder die Konsistenz des Speicherstands prüfen. Bei Fehlern gibt es Logmeldungen. Kein manuelles Zurücksetzen. Datenlücken während des Ausfalls bleiben sichtbar.

## Abnahme

- Auf genau einen Hauptprozess, einen watch.py und einen compare.py prüfen. Die Meldung V2-V5 resumed allein genügt nicht. Mindestens zwei fortschreitende Speicherstände prüfen. base.start bleibt 1797800167. Alle vier Konten müssen denselben fortgeschrittenen Zeitstempel haben. Keine nachträglichen Börsenorders.
- Den alten V3 separat berücksichtigen. Vorheriger Aufruf zur Rekonstruktion im ursprünglichen Kontext mit den bisherigen Modulen aus /app, UID/GID 10001 und ursprünglicher Protokollierung folgt unten. Erst nach Freigabe und Prüfung auf vorhandene Instanz und vollständige Historie verwenden. Den wiedergegebenen Stand gegen den vorher gesicherten Stand prüfen.
- Bei Fehlern der Zusatzüberwachung zuerst deren Protokoll prüfen. Default configuration als Rückweg startet den gemeinsamen Dienst erneut und erfordert ein entsprechendes Wartungsfenster.

```text
/usr/local/bin/python -B /data/scalper-v1/maker-volume-v3/maker_volume.py /data/scalper-v1/ledger.sqlite 1797758734 /data/scalper-v1/maker-volume-v3/status.json
```
