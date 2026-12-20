# Wartungsfenster für den Northflank-Dienst meridian-ai-scalper

Dieser Ablauf ersetzt die frühere Einzelanleitung für V2–V5. Die Umstellung betrifft nur diesen Dienst. Alle Dateien für den Altbestand liegen unter `/data/legacy-protect-20261220`. Der reguläre Start bleibt bis zur freigegebenen Wartung unverändert. Dieses Verfahren schützt vor Container-Neustarts mit erhaltenem Volume. Es ersetzt keine Sicherung gegen Ausfall oder Löschung des Volumes.

## Bestand vor dem Wechsel

- S1, S2 und S3 verwenden weiterhin die Transaktionen von `/data/scalper-v1/ledger.sqlite`. Darin liegen Konten, Modelle, Zeitstempel, Handelsprotokoll und Kurshistorie.
- Die übrigen Beobachter starten am Tick 1797758734. Das separate Archiv liest bestätigte Daten mit SQLite im Nur-Lese-Modus. Es sichert Referenzen aus drei Statusdateien und komprimierte Blöcke. Der Archivprozess ist eine Übergangshilfe und stoppt bei unerklärter Lücke, weniger als 2 GiB freiem Speicher oder Überschreiten von 1 GiB Archivgröße. Nach Umstellung wird er nicht mehr benötigt.
- Der Sicherungsprozess prüft den Nachbau gegen Maker mit Tiefenmodell, Sentinel, Forward mit beiden Kostenvarianten und Challenger sowie den bisherigen V3. Das Archiv dient zum Erstaufbau. Danach liest der Prozess nur die neuen Sekunden aus dem laufenden Ledger. Zwei Generationen `current.bin` und `previous.bin` enthalten versionierte, komprimierte JSON-Daten mit Prüfsumme. Sie werden ungefähr jede Minute erneuert. Für einen Ausfall müssen seit dem gespeicherten Stand alle bestätigten Ticks noch erhalten sein. Lücken des Marktdatenfeeds werden wie bisher verarbeitet.
- Der separate V2–V5-Lauf ab 1797800167 bleibt in seinem eigenen Verzeichnis. Keine Salden der beiden V3-Läufe zusammenführen.

## Freigabekriterien

Vor der Umstellung muss eine Freigabe für den gemeinsamen Neustart vorliegen. Image, Einzelinstanz, Mount und feste Modulversionen kontrollieren. Laufende Programme nicht manuell stoppen. In der Northflank-Shell folgende Prüfung ausführen.

```sh
cd /data/legacy-protect-20261220
sha256sum -c legacy.sha256
/usr/bin/setpriv --reuid=10001 --regid=10001 --clear-groups /usr/bin/env -i PATH=/usr/local/bin:/usr/bin:/bin PYTHONPATH=/app:/data/scalper-v1/maker-volume-v3 /usr/local/bin/python -Bu legacy_check.py
```

Die Prüfung muss die drei Ledger-Konten, zwei frische Speicherstände und Übereinstimmung der Referenzen ausweisen. Bei gerade wechselnden Dateien einen erneuten Versuch durchführen. Bei Abweichung, zu alten Daten oder falschen Prüfsummen den Wechsel aussetzen. Auch V2–V5 separat nach start.json, checkpoint.json und aktivem Zeitstempel prüfen. Bei einem ungeplanten Neustart vor der Umstellung die alten Referenzen und Sicherungen aufheben. Keine neue Startzeit als Ersatz akzeptieren. Eine manuelle Wiederherstellung ist dann erforderlich.

## Einmalige Aktivierung nach Freigabe

In Northflank unter CMD override die Option Custom command & entrypoint wählen. Entrypoint `/bin/sh -c`. Der folgende Command wird als ein einziges Argument mit den äußeren Anführungszeichen übergeben. Die Vorschau prüfen. Speichern startet den gemeinsamen Container neu.

```text
"/usr/bin/setpriv --reuid=10001 --regid=10001 --clear-groups /usr/bin/env -i PATH=/usr/local/bin:/usr/bin:/bin /usr/local/bin/python -Bu /data/maker-v2-v5-20261220/watch.py & exec /usr/bin/setpriv --reuid=10001 --regid=10001 --clear-groups /usr/bin/env PYTHONPATH=/app:/data/scalper-v1/maker-volume-v3 /usr/local/bin/python -Bu /data/legacy-protect-20261220/protected_worker.py"
```

Die geschützte Worker-Kopie lädt den letzten gültigen Stand und ergänzt alle danach bestätigten Sekunden vor dem ersten neuen Tick. Die frühere einzelne V3-Instanz ist nun Teil der wiederhergestellten Beobachter. Keinen weiteren V3-Prozess starten. Der separate Kontenvergleich hat einen eigenen Sperrmechanismus. Der Prozess für die laufende Sicherung startet nach der Wiederherstellung separat und erhält nur den Modulpfad.

## Abnahme und Störfall

- Zwei fortschreitende Speicherstände abwarten. Die Prüfung wiederholen und die Konten, offenen Positionen, Gebühren und ursprünglichen Startzeiten kontrollieren. V2–V5 separat auf Fortschritt prüfen. Die stündliche Rückfallebene bleibt bis zur erfolgreichen Abnahme erhalten.
- Bei Fehlern den letzten gültigen Stand, Vergleichsreferenzen, Archiv und Logs erhalten. Bei einem defekten aktuellen Speicherstand wird die vorherige Generation geprüft. Fehlen beide oder fehlt der Anschluss zum Ledger, keine neuen Konten initialisieren. Die Erstrekonstruktion aus dem Archiv nur getrennt prüfen. Das Archiv endet spätestens beim Wechsel.
- Rückkehr zu Default configuration würde erneut starten und alte Beobachter neu initialisieren. Nur nach gesonderter Entscheidung mit gesicherten Daten durchführen. Bei einem Imagewechsel müssen Startbefehl und Kompatibilität der Module erneut geprüft werden.

## Wiederaufnahme der Vorbereitung nach einer Unterbrechung

Diese Befehle gelten ausschließlich für die getrennte Sicherung während der Übergangszeit bei intakter ursprünglicher Sitzung und nach Prüfsummenabgleich. Keinen neuen Kontenlauf starten. Falls sich der Startzeitpunkt der laufenden Beobachter geändert hat, zuerst den alten Zustand separat rekonstruieren und gegenüber dem neuen Zeitraum abgrenzen. Keinesfalls Referenzen austauschen.

- Bei ausgefallenem Archiv zuerst die letzte bestätigte Sekunde in history.sqlite und die erste noch verfügbare Sekunde des Ledgers abgleichen. Nur bei vorhandenem Anschluss das Archivskript wieder aufrufen.
- Für den Wiederanlauf der Sicherung muss entweder eine gültige Generation oder das vollständige Archiv einschließlich der drei ursprünglichen Referenzen vorliegen. Die Ausgabe des ersten Wiederaufbaus kann wegen der niedrigen CPU-Priorität einige Minuten dauern. Zwei fortlaufende Meldungen über gesicherte Zustände abwarten. Die Sperrdateien nicht löschen.
- Die zusätzliche Archivierung braucht nach erfolgreicher Umstellung nicht mehr zu starten. Der geschützte Worker führt die regelmäßige Sicherung selbst nach. Bei unerklärten Lücken oder fehlenden Generationen die Ursache separat prüfen.

```sh
cd /data/legacy-protect-20261220
# Nur bei ausgefallenem Übergangsarchiv
nohup /usr/bin/setpriv --reuid=10001 --regid=10001 --clear-groups /usr/bin/env -i PATH=/usr/local/bin:/usr/bin:/bin /usr/local/bin/python -Bu archive.py </dev/null >>archive.log 2>&1 &
# Nur bei ausgefallener Zustandssicherung in der Übergangszeit
nohup /usr/bin/setpriv --reuid=10001 --regid=10001 --clear-groups /usr/bin/env -i PATH=/usr/local/bin:/usr/bin:/bin PYTHONPATH=/app:/data/scalper-v1/maker-volume-v3 /usr/local/bin/python -Bu legacy_recovery.py </dev/null >>warm.log 2>&1 &
```
