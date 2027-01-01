# QF67–68: synthetische gepaarte Vorwärtswochen

Isolierte Offline-Referenz, keine Marktdaten, Konten, Aktivierung oder Handelsregeln.
Sie prüft synthetische additive Werte für U und G; sie implementiert weder QF61–66
noch belegt sie deren korrekte Ausführung.

Der vorab festgelegte synthetische Takt ist eine Beobachtung je UTC-Minute,
Wochen sind Montag 00:00 bis zum nächsten Montag 00:00 exklusiv. Ab
04.01.2027 wird jede bis `as_of` abgeschlossene Woche ausgegeben, auch eine
vollständig fehlende. Unvollständige oder ungepaarte Wochen haben keine Summe
und keinen Vergleich; laufende Wochen sind noch nicht abgeschlossen. Eingaben
außerhalb abgeschlossener Wochen werden zurückgewiesen, nicht still verworfen.

Für beide Arme werden feste Regelidentitäten und deren Aufzeichnungszeit vor dem
Start verlangt. Jede Beobachtung enthält Zeit, Aufzeichnungszeit, Regelidentität
und einen endlichen `Decimal`-Wert. Abweichende Regeln, doppelte, fehlende,
verschobene oder ungleich datierte Minuten und unplausible Aufzeichnungszeiten
verhindern einen Vergleich. Für exakte Summen sind die Werte auf höchstens
18 Stellen vor und nach dem Dezimalpunkt und 36 signifikante Stellen begrenzt.
Jeder Wochenbericht enthält die eingegebenen Regeln und `as_of`. Diese Zeit-
und Regelangaben einschließlich `as_of` sind ausschließlich
Behauptungen der Eingabe: Die Referenz authentifiziert sie nicht und beweist
weder unveränderliche Vorabregistrierung noch tatsächlichen Datenempfang.

Test: `python -m unittest discover -s research/qf61-copilot -p 'test_*.py'`
