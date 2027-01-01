# WT241–270 · Abgrenzung und Reproduktion

[Prüfplan](PLAN.md) · [WT240](../wt240/README.md) · [WT180](../wt180/README.md) · [Betriebshandbuch](OPS.md)

## WT241–250 · Eine durchgehende Zeitachse

Die Zeitangaben sind UTC. Für SOLUSDT USD-M beginnt die Auswertung mit freiem Konto am 1. Oktober 2026 um 00 Uhr. Sie umfasst Kaskaden bis einschließlich der am 30. November um 23.45 Uhr beginnenden Viertelstunde. BTC hat 24 Stunden Vorlauf. Die Dezemberdaten erlauben Bestätigungen und das Schließen von im November ausgelösten Positionen. Erst danach wird nach Einstiegsmonat aufgeteilt. Die monatlichen Ergebnisse starten zum Vergleich jeweils rechnerisch bei 150 USDT, die gemeinsame Handelsfolge und Positionsbelegung bleiben erhalten.

Die beiden Monatsersten wurden bereits in WT180 betrachtet. Die zusammenhängenden Monate sind eine zusätzliche historische Stichprobe. Die Börse ist dieselbe und die Auswahl der Regel ist aus früheren Untersuchungen bekannt. Der Vergleich mit Tardis prüft Häufigkeiten nach Sekunde und Handelsseite. Eine Übereinstimmung ist kein Nachweis einzelner Orderidentitäten oder einer vollständigen Abbildung aller Liquidationen.

Das [CryptoHFTData-Archiv](https://www.cryptohftdata.com/exchanges/binance) wurde je Monat stundenweise geladen. Entsprechend WT240 zählen ausgeführte Zwangsorders mit gültiger Menge und Preis, für die Handelszeit und Empfang im selben Viertelstundenbalken liegen. Pro Richtung und Ereignissekunde zählt höchstens eine Beobachtung. Die Abdeckungstabelle enthält die Datei-Prüfsumme, alle gültigen Meldungen und die Meldungen nach Zeitprüfung. Fehlende Stunden gelten als unbekannt. Die Auswertung trennt dann die verbleibenden Abschnitte und beginnt jeweils mit freiem Konto. Diese Teilrechnungen sind kein zusammenhängendes Portfolio. Ein vor einer Lücke ausgelöster Trade wird anhand der separaten Kursreihe bis zum Ausstieg verfolgt.

[validate.py aus WT240](../wt240/validate.py) führt die Rechnung ohne Änderungen aus. Eine eindeutige Kaskade erfordert mindestens drei unterschiedliche Sekunden innerhalb von weniger als 60 Sekunden. OI muss fallen und der zuvor positive Druck in Kaskadenrichtung muss nachlassen. Vor dem Einstieg in diese Richtung muss die 24-Stunden-Änderung von BTC strikt positiv sein. Das gilt auch für Shorts. Stop 1,5 %, Ziel 2,5 %, zuerst Stop bei unklarem Kerzenverlauf. Ein Platz einschließlich Ausstiegskerze. Nominal zwei Drittel des jeweils aktuellen Kontos, 7/14/21 Basispunkte je Seite und zusätzlich historische Finanzierung. Kein Parametersuchlauf. Maximaler Rückgang zwischen Abschlüssen.

[Copilot #3861](https://github.com/Achi1984/meridian/blob/a2598ac85b4fca6196a67f480ce2e887143f7073/research/wt270-copilot/hold270_ref.py) bestimmt die Belegung ein zweites Mal anhand der einzeln simulierten möglichen Intervalle. Die Kontrolle prüft die Belegung, nicht den vorgelagerten Signalfilter.

### Durchgehende Rechnung bei unklarer Abdeckung

Die einzelnen Blöcke in months.json und trades.csv dienen nur der Quellenprüfung. Für die Schlussfolgerung gilt die separate Berechnung in [paths.json](paths.json). Der [zweite Abruf](https://github.com/Achi1984/meridian/actions/runs/53206555202) über den versionierten Downloadpfad ergab ebenfalls 39-mal HTTP 404. Auch wenn eine Datei wegen ausbleibender Meldungen fehlen kann, bleibt die Stunde in der konservativen Rechnung unbekannt. Die beiden Kontrolltage zeigen für die zwei dort fehlenden Stunden bei Tardis keine im selben Balken empfangenen Ereignisse. Wir belassen auch diese Stunden in der Unsicherheitsrechnung.

1. Alle 255 bekannten, vor Belegungsprüfung qualifizierten Signale bleiben verbindlich. Für die 156 Viertelstunden ohne Archivdatei wird ohne Erfindung von Liquidationsmeldungen geprüft, ob BTC, OI und Handelsdruck überhaupt eine Richtung zulassen. Der positive Ausgangsdruck schließt die Gegenrichtung aus. Nur 28 Zeitpunkte erlauben einen hypothetischen Einstieg.
2. [bounds270.py](bounds270.py) berechnet die Grenzen nach jedem Ereignis. Ein bereits belegter Platz verhindert jeden neuen Einstieg bis einschließlich des Ausstiegsbalkens. Bei freiem Platz muss ein bekanntes Signal gehandelt werden. Ein unbekanntes zulässiges Signal darf fehlen oder vorliegen. Für identische Belegungsenden genügen die niedrigste und höchste Kontogröße, weil alle weiteren Renditefaktoren positiv sind. Das Konto wird an keiner Lücke und an keinem Monatswechsel zurückgesetzt.
3. [paths270.py](paths270.py) zählt separat alle verschiedenen Positionenfolgen ohne Zusammenfassung nach Kapital auf. Sieben der 28 optionalen Einstiege werden in mindestens einem Pfad erreicht. Alle 32 Folgen werden zusätzlich mit der Copilot-Referenz zur Belegung abgeglichen. In jedem Pfad bleibt die am 31. Oktober um 13 Uhr UTC eröffnete Position bis einschließlich 1. November um 12.15 Uhr UTC belegt. Für die Monatsdarstellung ist der Einstiegsmonat maßgeblich. Die Spalten end, double und triple sind jeweils Minimum und Maximum.
4. Die Spannen sind modellbedingte Grenzen unter der Annahme, dass vorhandene Stunden und Marktdaten verlässlich sind. Sie sind keine Konfidenzintervalle, Wahrscheinlichkeiten oder beobachteten Kontostände. Unbemerkte Ausfälle innerhalb vorhandener Stunden, Ausführungsabweichungen und vor dem 1. Oktober eröffnete Positionen sind nicht erfasst.

## WT251–260 · Kursweg im Dezember

Die Prüfsumme der WT240-Handelsfolge und die elf Einstiegspreise sind fixiert. Der erste Umsatz jeder Einstiegskerze muss den Preis bestätigen. Die Tagesarchive vom 6. bis 8. Dezember werden auf SHA-256, Reihenfolge, Zeit, Preis und Menge geprüft. Auswertung vom Einstieg bis zum ersten Stop- oder Zielkontakt einschließlich dieser Transaktion. Danach gibt es keine Rückschau auf spätere Kurse. Maximale günstige und ungünstige Bewegung sind vor Kosten in Positionsrichtung gemessen und schließen den Nullpunkt ein. Ein Stopkontakt kann über den Modellstop hinausreichen. Das Modellkonto verwendet unveränderte WT240-Renditen.

Die Bruttowirkung ergibt sich aus der ursprünglichen Kontogröße vor jedem Trade und dem Modellziel bzw. Stop. Der Unterschied zwischen einfacher und doppelter Kostenrendite isoliert die Ausführungskosten. Die Restgröße ist die signierte Finanzierung. Alle Komponenten beziehen sich auf dieselbe Kapitalfolge. Es handelt sich um eine Ergebniszerlegung ohne Neuberechnung der Positionsgrößen.

[Claude #3859](https://github.com/Achi1984/meridian/blob/a69976d4aedccb1d611637cee0fa0b104fe81507/research/wt270-claude/path270_ref.py) prüft die Extrembewegungen anhand verdichteter Preisfolgen mit den Extremwerten und dem ersten Kontakt. Diese Kontrolle wiederholt nicht die vollständige Extraktion aus Millionen Einzeltransaktionen. Der Marktvergleich in context.csv verwendet vor dem Einstieg nur abgeschlossene Kerzen. first_15m_pct ist die Bewegung in Positionsrichtung innerhalb der ersten Kerze nach Einstieg und dient nur der Beschreibung. Für alle elf Trades liegt diese Kerze vor dem ersten Kontakt.

## WT261–270 · Tests und Betrieb

Für die befristete Probe dienen ein temporäres Verzeichnis und eine neue SQLite-Datenbank. Nach 120 Sekunden wird bei laufendem Schreiber gesichert und die Sicherung in eine neue Datei zurückgespielt. Das Original läuft weitere 30 Sekunden, dann folgt ein 210-Sekunden-Test der wiederhergestellten Kopie. Die fehlenden Sekunden müssen als Lücke sichtbar bleiben. Die Vorlage im Betriebshandbuch wird dabei nicht installiert. Zugangsdaten sind nicht erforderlich.

## Reproduktion mit Python 3.12 unter Linux

Im Verzeichnis research/wt270 benötigen die Offline-Tests den vollständigen Forschungszweig einschließlich früherer WT-Module. Befehle mit Netzwerkzugriff nur in einer separaten Arbeitskopie verwenden. Keine lokalen Datenbanken oder vollständigen Marktdaten übertragen.

```bash
sha256sum -c SHA256SUMS
python3 -m unittest discover
python3 check270.py
```

Neue Erhebung mit den Paketen aus ../wt240/requirements.txt und öffentlich erreichbaren Archiven. Die Monatsabrufe benötigen unter dem anonymen Anfragelimit jeweils mindestens 12 Minuten. Bei geänderten Archiven die Prüfsummen und Fehlermeldungen vergleichen.

```bash
python3 archive270.py 10
python3 archive270.py 11
python3 inputs270.py
python3 months270.py
python3 retry270.py
python3 bounds270.py
python3 paths270.py
python3 loss270.py
python3 review270.py
python3 check270.py
```

Für context270.py werden zusätzlich die ursprünglichen lokalen inputs.json aus WT240 benötigt, die über ../wt240/inputs240.py in dessen Arbeitsverzeichnis erzeugt wurden. Die damals verwendeten Tagesdateien können später durch Monatsarchive ersetzt sein. context270.py bricht bei einem abweichenden Quellenmanifest ab. rehearsal.py ist ausschließlich die befristete Netzprobe.

[Monatsabrufe](https://github.com/Achi1984/meridian/actions/runs/53204969162) · [Kurs- und Transaktionsprüfung](https://github.com/Achi1984/meridian/actions/runs/53205053352) · [Wiederanlaufprobe](https://github.com/Achi1984/meridian/actions/runs/53205139770)
