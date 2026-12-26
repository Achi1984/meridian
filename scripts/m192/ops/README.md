# M19.17 · Kursqualität und Osiris-Wiederanlauf

**42 von 1.000 Zeilen bestanden die strengere Datenprüfung.** Das ist die Zahl vollständiger, zeitnaher OKX-Spotfenster nach den unten festgelegten Anforderungen. Sie sagt nichts über die Handelbarkeit von Perpetuals oder die Anzahl von Einstiegssignalen aus. Die Prüfung lief isoliert. Es wurde kein Dienst gestartet oder geändert.

## Datenstand

[Messung am 26.12.2026 um 17:45 Wien](snapshot.json). GitHub-Quellen mit Blob-ID zum Abgleich späterer Stände.

- [Spot Discovery](https://github.com/Achi1984/meridian/blob/paper-dashboard-data/spot-discovery.json), 17:42:04, `8800c50962d178623a34236968bac0294015c26d`. 949 aktuelle Preise, 51 veraltet. Davon 47 ohne eindeutig unterstützten Vertrag, drei ohne passenden Basispool, einer ohne beidseitigen Handel im Stundenfenster. HTTP 429 bei CoinGecko und 451 bei Binance. Die Fehler lassen sich keinem einzelnen Kurs sicher zuordnen.
- 901 weitere Zeilen hatten keine verifizierten Intervalle. 48 Zeilen mit Intervallen enthielten einen KuCoin-Markt (KAS) und fünf OKX-Märkte mit wenigstens einer Nullvolumenkerze (RLUSD, AVAX, AAVE, INJ und MAGIC). Nullvolumen kann korrekt sein. Die vorsichtige Sperre betrifft hier nur die Verwendbarkeit für den Volumenvergleich.
- [V12](https://github.com/Achi1984/meridian/blob/v12-data/output/report.json), 17:21:26, `4c209f4fc11e81cf7732f0063723e59dbd2fe603`. Die 948 aktuellen Kurse und 103 vollständigen Fenster stammen aus einem älteren Bericht mit anderer Auswahl.
- [Northflank](https://github.com/Achi1984/meridian/blob/paper-dashboard-data/northflank-status.json), 17:18:51, `38b0dc2a170a679af26aecba51a6e7c75c4d1513`. 48 erfolgreiche Statusproben. Die Laufzeit des Backends sank um 13:21:34. Über den separaten Osiris-Prozess liegt kein entsprechender Nachweis vor.

## Prüfregeln

Der Rückgabewert von scanner enthält ausschließlich freigegebene IDs für die Datenprüfung. Ein über zehn Minuten alter Scan, nicht eindeutige Ränge oder doppelte IDs sperren den gesamten Satz. Jede Zeile benötigt einen positiven, als aktuell markierten Preis mit höchstens 30 Minuten Alter, eine bestätigte OKX-USDT-Zuordnung und drei abgeschlossene, lückenlose Fünfminutenkerzen mit positiven Preisen und Volumina. Ende höchstens zehn Minuten alt. Eröffnung, Schluss und Umsatz müssen zur Viertelstunde passen. Die Schwellen sind vorsichtige neue Prüfannahmen ohne Renditeoptimierung. Sie verändern keine Handelsregeln.

Für [#2541](https://github.com/Achi1984/meridian/pull/2541) und [#2546](https://github.com/Achi1984/meridian/issues/2546) prüft restart den Zustand einer hypothetischen separaten Instanz. Vor einem Wiederanlauf müssen die bestehende PostgreSQL-Sperre 25420001 gehalten und die vollständige Historie der letzten 24 Stunden einschließlich des letzten Versuchs davor geprüft sein. Geprüft werden mindestens 20 Minuten Abstand, höchstens 72 Versuche in einem rollenden Tag, kein Anlauf bei fehlenden Belegen, ungültigem Schema, leerer Abdeckung oder HTTP 401/403/429. Auch reservierte, abgebrochene Versuche zählen. Weitere Nutzer desselben API-Kontingents bleiben ungeprüft.

Der Offline-Aufruf hat keinen Datenbankzugriff und setzt keine Sperre voraus. Darum lautet die konservative Entscheidung stop_no_lock. Ohne eigene Instanzkennung und Startzeit bleibt der Wiederanlauf unbekannt. Bei belegtem Start gilt ein passender erfolgreicher Versuch nach dem Start als Lebenszeichen. Nach über 40 Minuten ohne diesen Beleg wird der Start als überfällig markiert. Das belegt keine automatische Auslösung. Die Zeitsperre liegt am 31.12.2026 um 23:00 UTC, Anlaufstopp 15 Sekunden davor. Die [Korrektur am Sammler](../../m19/health/osiris-vienna.diff) ist weiterhin nicht ausgerollt.

## Lokale Reproduktion

Aus diesem Ordner mit Python 3.12 und dem benachbarten M19.05-Stand aus #2610. Optional folgen die chronologisch sortierten Versuche und die Startinformation. Pro Versuch ISO-Zeit at, HTTP-Code status, Zahl auswertbarer Paare valid und anonymisierte instance. Startinformation mit at und instance. Keine Zugangsdaten einlesen.

```sh
python -B -m unittest -q
python -B gate.py spot.json v12.json north.json
python -B gate.py spot.json v12.json north.json attempts.json boot.json
```

Alle Altersprüfungen verwenden die aktuelle Uhrzeit. Spätere Abrufe desselben Stands führen daher erwartungsgemäß zur Sperre. Sämtliche Eingaben müssen vor 2027 Wiener Zeit liegen.
