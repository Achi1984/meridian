# WT240 ausführen

Python 3.12 unter Linux, Arbeitsverzeichnis research/wt240. Die Module aus den älteren WT-Verzeichnissen bleiben auf dem Stand des Eltern-PR #3828. Die Prüfdaten sind auf den Dezember 2026 festgelegt.

## Offline

```bash
python3 -m unittest discover
sha256sum -c SHA256SUMS
```

Die Tests benötigen keine Börsenschlüssel. Sie prüfen unter anderem doppelte Meldungen, falsche Märkte, Neustart, Verbindungswechsel, UTC-Grenzen, fehlendes OI, Stop-Vorrang, BTC-Gleichstand, die Übergabe vom Sammler an die Auswertung und die gespeicherten Zusammenfassungen.

## Historische Reproduktion

In einer separaten Arbeitskopie mit Internetzugriff laufen diese Befehle. Öffentliche Datenanbieter können Archive später austauschen. verify240.py meldet Abweichungen. Die großen lokalen Marktdaten werden nicht mit dem Bericht verteilt.

```bash
python3 -m venv /tmp/wt240-env
source /tmp/wt240-env/bin/activate
python -m pip install -r requirements.txt
python sources.py
python inputs240.py
python verify240.py
python audit240.py
```

sources.py erzeugt hours.json mit UTC-Millisekunden und dem Hash der jeweiligen Parquet-Datei. Geprüft werden Symbol, Richtung, Ereigniszeit, Empfang, Handelspreis und Füllmenge. Vollständig ausgeführte sowie teilweise ausgeführte abgelaufene Orders werden berücksichtigt. Fehlende Stunden sperren die jeweilige Gesamtwertung. inputs240.py kombiniert Binance-Kerzen, Open Interest, Funding und den Tardis-Vergleichstag. Bei fehlenden Dezember-Monatskerzen wurden Tagesarchive genutzt. Die tatsächlichen Quellen stehen in archives.json. Beim Nachladen kann ein inzwischen veröffentlichtes Monatsarchiv zum abweichenden Quellenmanifest führen.

Nur in einer neuen Auswertungskopie erzeugen `python validate.py` und danach `python evidence.py` die veröffentlichten Tabellen erneut. Die Reihenfolge in results.json unter summary entspricht Name, Trades, fehlenden Abschlüssen, Einstiegstagen, Gewinnen, Endkapital, maximalem Rückgang in Prozent, Endkapital bei doppelten und dreifachen Kosten, Endkapital ohne die drei besten Einstiegstage, längster Verlustserie und den drei besten Tagen. Weil die Zusatzwoche nur drei Einstiegstage enthält, ist die Auslassung aller drei ohne Aussagekraft.

## Eigener Sammler

Beispiel für einen befristeten Test in einem separaten, beschreibbaren Datenverzeichnis mit lokalen POSIX-Sperren. Der Datenbankpfad darf nicht öffentlich bereitgestellt werden.

```bash
python collector.py /tmp/wt240-test.db 75
```

Ohne das Sekundenargument läuft der Sammler bis zum Abbruch. Er verbindet sich mit exponentieller Pause bis 60 Sekunden neu. Der Speicherbedarf wächst mit der Laufzeit. Vor einem Dauerbetrieb sind Speicherüberwachung und Archivrotation zu regeln. Die Datei enthält öffentliche Marktdaten und lokale Betriebsdiagnosen. Der Sammler hat keine Handelsfunktion und greift auf keine Konten zu.

Für eine spätere Offline-Prüfung liest `python recorded.py DATABASE CONTEXT START_MS END_MS` die Datenbank schreibgeschützt. START_MS und END_MS markieren ein halboffenes Intervall im UTC-Viertelstundenraster. Die Verbindung muss das Intervall abdecken. CONTEXT ist eine separat aufbereitete Marktdatei im WT180-Raster. Sie muss die abgeschlossenen Balken für Vorlauf, Bestätigung und vollständige Ausstiege enthalten. Der Sammler erfasst selbst keine historischen Kerzen, OI oder Funding.

| Feld | Inhalt |
|---|---|
| symbol, reference | SOLUSDT, BTCUSDT |
| origin_ms, bar_ms, closed_until_ms | UTC-Beginn am Index 0, 900000, exklusive letzte Zeitgrenze |
| occupied_through_ms | Beginn der letzten belegten Kerze oder 0 bei freiem Start |
| bars, btc | Ab Index 0 je Kerze Open, High, Low, Close, Volumen, aggressives Kaufvolumen |
| oi, rates | Objekte mit Balkenindex als Schlüssel und OI bzw. Fundingrate als Bruch |
| gaps | Indizes ungeklärter Fundingtermine |

Fehlende Statistikdaten und noch offene Positionen dürfen nicht als Nullrendite ergänzt werden. Der Datenlieferant muss das vollständige Fundingraster einschließlich Lücken und die Zuordnung zur UTC-Zeit vorab prüfen. Die Herzschlagprüfung bezieht sich ausschließlich auf die Aufzeichnung des Liquidationskanals.
