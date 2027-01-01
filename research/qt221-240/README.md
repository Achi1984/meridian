# QT221–240 · BTC und ALGO auf OKX Spot

[Festlegung #3540](https://github.com/Achi1984/meridian/issues/3540) · [Vergleich #3541](https://github.com/Achi1984/meridian/issues/3541) · [Ausführung und Kelly](execution.md)

Der Beobachter benötigt keine Zugangsdaten. Er zeichnet öffentliche Daten auf und simuliert Referenzgeschäfte. Kein Zugriff auf Meridian-Dienste, keine Orders und keine automatische Bereitstellung. Ein BTC-Zusatznutzen für ALGO 120 ist offen. Die Minutendiagnose ist keine Änderung des 120-Minuten-Signals.

## QT221–225 · Empfang

1. Python 3.12 unter Linux mit websockets==16.0, synchronisierter UTC-Uhr und eigenem persistentem Verzeichnis. Ein Prozess, kein Netzlaufwerk. Das Dockerfile erwartet Schreibrecht für UID 10001 auf /data. Die Archivgröße wächst mit der Marktaktivität. Kapazität und laufende Sicherungen vor dem Start prüfen.
2. Optional rund 215 Sekunden mit `python collector.py smoke /tmp/neuer-test` prüfen. Das Verzeichnis ist für den Versuch gesperrt.
3. Vor dem 3. Januar 2027 um 00:00 UTC `python collector.py record /data` mit dem fixierten Stand starten. Bei Neustart dasselbe Verzeichnis verwenden. Ein später Erststart scheitert. Änderungen der vier Python-Dateien sperren die Fortsetzung. Die lokale Prüfsumme ergänzt die datierten GitHub-Stände. Sie garantiert keine unveränderte Systemuhr.
4. Über [OKX](https://www.okx.com/docs-v5/en/) kommen books und trades für ALGO-USDT und BTC-USDT. Empfangszeit je Nachricht beim Auslesen des WebSockets, kein Hardware-Zeitstempel. UTC-Stunden und neue Verbindungen beginnen eine neue gzip-Datei. SQLite sichert abgeschlossene Ergebnisse separat. Nach hartem Abbruch kann die letzte gzip-Datei unvollständig sein.
5. Snapshot vor Deltas, prevSeqId muss anschließen. Leere Wiederholungen ohne Sequenzfortschritt zählen nicht. Bei Sequenzlücken, gekreuztem Buch, ungültiger Zeit oder über fünf Sekunden Buchpause werden beide Bücher verworfen und neu abonniert. Offene Beobachtungen verfallen. Der Export ergänzt fehlende Minuten als gap, zu wenig Tiefe als depth und verfallene Ausführungsfenster als timeout. Bei Absturz oder Reset umfasst gap auch verlorene offene Beobachtungen.

## QT226–230 · Zeit und Merkmale

Pro Entscheidungsgrenze t zählt nur die vollständig empfangene Vorperiode [t−60s,t). Die erste Teilminute verfällt. Pro Buchänderung zählt am unveränderten besten Preis die Mengendifferenz, bei Verbesserung die neue Menge und bei Verschlechterung die weggefallene Menge mit negativem Vorzeichen. Geldseite minus Briefseite wird über die Minute summiert und durch die mittlere halbe Summe beider Spitzenmengen je Update geteilt. Separat wird das vorzeichenbehaftete Handelsvolumen derselben Minute je Trade-ID erfasst. Es ist kein Prädiktor.

Latenzersatz ist die zuletzt vor t beobachtete Differenz zwischen Empfangs- und Börsenzeit je Markt, mindestens 1 ms. Das ist keine gemessene Orderlaufzeit. Einstieg am ersten aktualisierten Buch mit Börsenzeit ab t plus dieser Verzögerung. Ausstieg am ersten Buch mit Börsenzeit ab lokalem Einstieg plus 60 Sekunden. Beide haben jeweils fünf Sekunden Zeit ab Sollgrenze t bzw. Einstieg plus 60 Sekunden. Kein Auffüllen mit späteren Preisen. Der spätere Empfang beider Ausstiege ist exit_ms. Keine Ergebnisse über die Trennlinie hinweg. Gebühren sind Szenarien.

## Auswertung

Ab 2. Februar 00:00 UTC einmalig `python collector.py fit /data` und mit BTC51–60 `python validate60.py fit /data/fit.csv /data/fit.json` ausführen. Keine Testdaten sichten. Ab 3. April 00:00 UTC beendet sich die Aufzeichnung. Dann folgen `python collector.py all /data`, `python validate60.py final /data/all.csv /data/fit.json /data/report` sowie separat `python execution.py /data/all.csv`. Alle Zeitangaben 2027. Bei ungenügender Tagesabdeckung keine Entscheidung. Die Dateien der beiden PRs liegen in getrennten Verzeichnissen.

## Technische Prüfung

`python -m unittest` im Verzeichnis. Externe Gegenproben mit ofiref.py aus [#3544](https://github.com/Achi1984/meridian/pull/3544) Stand 3660ab81cafbfb57ac352dac54e4192cded536a3 und vwap_ref.py aus [Claude](https://github.com/Achi1984/meridian/actions/runs/53160231874) im PYTHONPATH über `python check_refs.py`. Alle 1.000 OFI- und 2.000 Renditevergleiche bestanden. Keine Auswahl nach Ertrag.

Am 1. Januar 2027 wurden außerhalb der Studie rund 215 Sekunden öffentlicher Stream separat aufgezeichnet und durch Engine abgespielt. 1.876 BTC- und 796 ALGO-Buchnachrichten sowie 394 BTC- und 34 ALGO-Handelsnachrichten ergaben zwei vollständige Minutenpaare. Eine Größenordnung von 239 kB in diesem kurzen komprimierten Mitschnitt entspricht linear rund 8,6 GB in 90 Tagen, ohne SQLite, Sicherung und Spitzenlast. Kompression und Betriebsvolumen können stark abweichen. Kein dauerhafter Prozess eingerichtet. Docker-Build lokal nicht geprüft.
