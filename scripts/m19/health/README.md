# M19.05 · Betriebsprüfung am 26.12.2026

**Die Scanner liefern Daten. Bei Osiris ist die Zeitgrenze im Entwurf eine Stunde zu spät.** Keine Eingriffe in laufende Dienste, Zeitpläne oder Paperbots. Alle Zeiten unten in Wien.

## Messungen

Auswertung um 17:26:35 anhand der gespeicherten [Kennzahlen](snapshot.json).

| Quelle | Stand | Befund |
|---|---|---|
| [Spot Discovery](https://github.com/Achi1984/meridian/blob/paper-dashboard-data/spot-discovery.json) | 17:22:01 | Alle 1.000 Ränge genau einmal. 948 Kurse beim Scan aktuell, 52 veraltet, kein Ersatz. Einmal CoinGecko HTTP 429 und einmal Binance HTTP 451. |
| [V12](https://github.com/Achi1984/meridian/blob/v12-data/output/report.json) | 17:21:26 | 948 aktuell, 52 veraltet. 103 von 103 angefragten Fenstern vollständig. Quelle 261 Sekunden älter als Bericht. |
| [Northflank](https://github.com/Achi1984/meridian/blob/paper-dashboard-data/northflank-status.json) | 17:18:51 | 48 von 48 Proben erfolgreich. Um 13:21:34 sank die gemeldete Laufzeit auf 1.794 Sekunden. Letzte Probe mit Datenbank, Engine und aktuellem Marktstatus erfolgreich. |
| [Osiris #2541](https://github.com/Achi1984/meridian/pull/2541) | offen | Kein Export der Versuche verfügbar. Die allgemeine Backend-Prüfung belegt weder Aktivität noch Neustart dieses separaten Sammlers. |

Git-Blobs Spot `8a9fb43b8a200be7d641334023edd2f8f68b7a35` und V12 `4c209f4fc11e81cf7732f0063723e59dbd2fe603`. Die verlinkten Zweige ändern sich. Unter den 52 ungelösten Spot-Kursen fehlen 47 eindeutige Verträge, vier passende Pools und einmal beidseitiger Handel. „Aktuell“ erfordert die positive Frischemarkierung und höchstens 30 Minuten Alter beim Scan. Davon unabhängig waren in dieser Stichprobe nur für 48 der ersten 100 Ränge und einen weiteren Rang tatsächlich Kerzen verfügbar. Die beiden HTTP-Befunde belegen keine Ursache für einzelne Kurslücken.

Die Zeitpläne im Hauptzweig sehen Spot-Prüfungen alle fünf und Northflank-Proben alle 30 Minuten vor. Ein einzelner Scan belegt keine lückenlose Historie. Ungeprüft bleiben weitere Sammler ohne eigene Laufbelege sowie Neustarts zwischen Proben ohne sichtbaren Laufzeitrückgang.

## Osiris vor dem Jahreswechsel

Geprüfter [Quellstand](https://github.com/Achi1984/meridian/blob/e43c8b5a202016267ffc5e8047305cce7c699a80/scripts/osiris/collector.mjs) von #2541. UTC-Mitternacht entspricht 01:00 Wien. Der [isolierte Änderungsvorschlag](osiris-vienna.diff) setzt die Grenze auf 31.12.2026 um 23:00 UTC, prüft zusätzlich vor der Datenbankverbindung und unmittelbar vor der Anfrage. Bei einem Abbruch nach der Reservierung bleibt der Versuch mit Status 0 protokolliert. Der Grenztest scheiterte am Original und bestand mit der Änderung unter Node 24. Keine Aktivierung. Vor Einsatz muss die laufende Fassung geprüft werden. Der Prozess verwendet ein Datenbank-Lock gegen parallele Instanzen. Ein automatischer Wiederanlauf nach Containerwechsel bleibt in [#2546](https://github.com/Achi1984/meridian/issues/2546) offen.

## Lokale Prüfung

Nur lokale Exportkopien vor dem Stichtag verwenden. Python 3.11 oder neuer. Aufruf im Verzeichnis der Prüfung.

```sh
python -B -m unittest -v
python health.py spot-discovery.json report.json --northflank northflank-status.json --as-of 2026-12-26T16:26:35Z
```

Optional liest `--events osiris.json` eine chronologisch sortierte Liste von Versuchen mit ISO-Zeit `at`, HTTP-Status `status`, nutzbaren Paaren `valid` und optionaler anonymisierter Instanzkennung `instance`. Zwei Sollperioden ohne Erfolg (über 40 Minuten) gelten als Warnung. Verschiedene Instanzen belegen keinen automatischen Neustart. Keine Schlüssel oder Rohantworten einlesen.

Grenztest ausschließlich in einer separaten lokalen Testkopie des genannten Osiris-Commits mit bereitgestelltem M19-Verzeichnis im Repo-Stamm.

```sh
git apply scripts/m19/health/osiris-vienna.diff
node scripts/m19/health/test_cutoff.mjs scripts/osiris/collector.mjs
```
