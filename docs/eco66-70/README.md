# ECO66–70 · Lokaler Wiederanlauf und Schutz vor Doppelbuchungen

27.12.2026 · Nur künstliche Kaufereignisse. Keine Handelsanbindung, keine historischen Daten, keine Aktivierung. M19.183 und Sperre 2027 unverändert. Dieses Testmodell ist keine Freigabe für Paper oder Echtgeld.

## Reproduktion

Im privaten Paket aus end70 mit Python 3.11+ und Standardbibliothek arbeiten. GitHub enthält die neuen Prüfscripte. Der benachbarte Ordner end65 enthält das frühere Modell. Die zusätzliche Regression benötigt next und references55 aus dem Paket. Alle Datenbanken liegen in temporären Testordnern.

    sha256sum -c SHA256SUMS
    python -B -m unittest -v
    python -B acceptance70.py > /tmp/eco70.json
    cmp results70.json /tmp/eco70.json

## Modell und Invarianten

ECO66 erzeugt eine lokale SQLite-Datei exklusiv. Beim Wiederöffnen ist eine automatische Neuanlage ausgeschlossen. Jede Buchung prüft die gespeicherte Folge sowie die verketteten SHA-256-Prüfsummen und rekonstruiert den Zustand. Transaktionen sperren konkurrierende Schreiber vor der Prüfung. Budget, Gebühren und Beträge werden in Millionsteln USDT geführt. Die Kaufreservierung aus ECO65 gilt für alle offenen Aufträge in dieser Datei gemeinsam. Jeder erneute Aufruf liest die gesamte Folge. Für große Datenmengen ist dieser Prototyp ungeeignet.

ECO67 beendet je einen eigenen Prozess hart vor und nach dem Commit für Reservierung, Teilkauf, Abschluss und Journalabgleich. Ein noch nicht gespeichertes Ereignis muss nach Neustart einmal angenommen werden. Ein gespeichertes Ereignis muss auch bei verlorener Antwort als Wiederholung erkannt werden.

ECO68 verlangt eine stabile Kennung pro Kaufabsicht. signal_key bildet im begrenzten Testbereich Konto, Bot und synthetische Kerzennummer ab. Ein anderer Schlüssel gilt als anderer Auftrag. Der Aufrufer muss dieselbe Kennung wiederverwenden. NEW heißt lokal gespeichert und ist keine Anweisung zur Übermittlung. Einzelne Ausführungskennungen müssen innerhalb der Datei eindeutig sein. Identische Wiederholungen bleiben wirkungslos. Konflikte sperren weitere Buchungen dauerhaft. Es gibt keine automatische Entsperrung.

ECO69 gibt ungenutzte Reserven erst nach zwei passenden endgültigen Meldungen frei. Die Abschlussmeldung enthält Anzahl, Menge, Wert und Gebühren. Eine getrennte Journalmeldung listet die einzelnen Ausführungen. Der Prüfer berechnet die Beträge mit Bruchrechnung neu. Beide Meldungen sind in den Tests künstlich. Ihre Herkunft und Endgültigkeit sind vorausgesetzt. Bei fehlender Bestätigung bleibt die Reservierung bestehen. Fehlerhafte Eingaben sperren das Modell. Eine Sperre verlangt manuelle Untersuchung.

ECO70 umfasst 29 neue Tests. Die 50.000 ECO65-Rechenfälle sowie 27 Vergleiche mit archivierten Claude- und Copilot-Modulen sind zusätzliche Regressionen der früheren Kaufrechnung, keine Wiederanlauftests. Reale Doppelorders bei einem Broker, Stromverlust, mehrere Server, Rückspielen eines älteren vollständigen Datenbankstands und absichtliche Manipulation mit Neuberechnung der Prüfsummen sind nicht abgedeckt. Keine externe Abnahme.
