# V12.30 · BTC-Ereignisstudie

[Erster Vergleich](snapshot.md) mit Archiv v12-data c30daa3cb7b3b3a6c7d87cd3cd7a9b986ac30266.
Die zwei Zeitfenster sind explorativ. Das Archiv war bereits bekannt.
Kein echter Vorwärtstest und keine Veränderung von Paperkonten.

Jede abgeschlossene UTC-Stunde mit mindestens 0,6 % absoluter Bewegung
vom ersten Open bis zum letzten Close löst zwei Gegenproben aus.
Einstieg zum folgenden Open, Ausstieg eine Stunde später, ohne Stop.
Es gibt keine Überschneidung innerhalb einer Idee. Beide Ideen nutzen
dieselben Zeitpunkte. Kein Summieren über Varianten oder Volumengruppen.
Verglichen werden die ersten 42 und die letzten 18 Tage. Die ersten
25 Stunden dienen der Historie. Ausstiege im Folgefenster sind ausgeschlossen.

Niedrig bedeutet weniger als die Hälfte des Medianvolumens der 24 Stunden
vor dem Signalintervall. Hoch beginnt beim Doppelten. normal+high überspringt
niedriges Volumen. Festes Nominal von 1.000 USDT, keine Wiederanlage.
Modell je Seite 5 Basispunkte Gebühr und 2 Schlupf, unter Stress jeweils
doppelt. Archiviertes Funding alle acht Stunden zum Open, vor dem Einstieg
und vor dem Ausstieg abgerechnet. Kein Nachweis realer Ausführbarkeit.
Tage zählen Tage mit Signalen. Fehlende Gruppen haben keine Beobachtungen.
Die Schwellen sind Testannahmen. Keine automatische Strategieauswahl.

Lokal python3 scripts/hunter/hunt.py inputs/history.json ausführen.
hunter.json enthält die Einzelereignisse und Gruppen. Neue Tagesberichte
überlappen. Identische Ereignisse niemals als neue Stichprobe addieren.
