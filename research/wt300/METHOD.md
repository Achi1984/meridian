# WT271–300 · Prüfverfahren

Die Festlegung steht in [#3893](https://github.com/Achi1984/meridian/issues/3893) und PLAN.md. Untersucht wird SOLUSDT USD-M auf Binance mit vier zusammenhängenden historischen Monaten. Die Monatsersten wurden bereits in Stichproben verwendet. Die Auswertung ist retrospektiv und nur teilweise unabhängig. Keine Auswahl des besten Monats, keine Parametersuche.

## WT271–278 · Daten und Basis

- UTC vom 1. Juni bis einschließlich 30. September 2026 nach Kaskadenkerze. Vorlauf ab 31. Mai für BTC, Nachlauf im Oktober für Bestätigung und offene Positionen. Start ohne Position. Jede Position blockiert einschließlich ihrer Ausstiegskerze. Kein Neustart zum Monatswechsel.
- CryptoHFTData nach Empfangsstunde, SHA-256 vor Dekompression, optional Zstandard, Parquet. Nur positive Füllungen. Handels- und Empfangszeit müssen den WT240-Zeittest bestehen. Je Richtung deduplizierte Handelssekunden. Mindestens drei unterschiedliche Sekunden innerhalb von weniger als 60 Sekunden in einer Viertelstunde. Beide Richtungen gleichzeitig verwerfen.
- WT180 prüft fallendes Open Interest, anfängliches Übergewicht aggressiver Käufe bzw. Verkäufe und sinkenden relativen Druck in der Folgekerze. BTC-Schlusskurs über dem Stand 24 Stunden zuvor, auch für Short-Signale. Einstieg zur nächsten Eröffnung nach Bestätigung.
- Kontrollabgleich mit Tardis an jedem Monatsersten nach Handelssekunde und Seite einschließlich Mehrfachmeldungen. Die drei Werte in results.json unter control sind Referenz, verwendbare Archivmeldungen und Schnittmenge. Übereinstimmung belegt keine Vollständigkeit des zugrundeliegenden Börsenfeeds.
- coverage.csv enthält eine Zeile je Empfangsstunde. Quellen der Markt-, OI-, Funding- und Kontrollreihen in sources.json. Ein fehlendes Archiv ist kein Beweis für null Liquidationen.

## WT279–286 · Separate Gewinnsicherung

SL 1,5 % und TP 2,5 % ab Eröffnung. Bei beidseitiger Berührung hat der Stop Vorrang. Ab der zweiten Kerze wird zuerst die Eröffnung geprüft. Bei ungünstigem Sprung gilt der Eröffnungskurs, bei günstigem maximal das Ziel. Nur im Pfad secure wird nach einer überlebten Kerze mit mindestens 1,5 % günstiger Bewegung der Stop ab der nächsten Eröffnung auf 0,5 % Bruttogewinn gestellt. Preise der beiden neuen Schwellen werden dezimal berechnet. Ein Kursloch oder Kosten können den Gewinn aufzehren. Kein nachträglicher Ausstieg in der Aktivierungskerze.

## WT287–294 · Richtungsvergleich

follow handelt in Richtung der Zwangsorder. reverse dreht nur die Position nach derselben vollständig bestätigten Beobachtung. Jedes Konto startet mit 150 USDT und verwendet zwei Drittel seines jeweiligen Werts als Nominal. Kosten 7, 14 oder 21 Basispunkte je Seite auf den jeweiligen Umsatz. Funding nach Einstieg bis einschließlich Ausstieg mit Vorzeichen und jeweiligem Eröffnungskurs. Das Modell prüft weder verfügbare Orderbuchtiefe noch reale Fills.

Die Portfolios belegen ihre Plätze unabhängig. Der zusätzliche Paarvergleich verwendet genau die Basiseinstiege. Abweichende Haltedauern dürfen dort überlappen. avg_bp ist der Mittelwert der einzelnen Differenzen im Kontorenditebeitrag in Basispunkten. better und worse vergleichen nach einfachen Kosten, capped_tp zählt Sicherungsausstiege vor einem späteren Basisziel. Diese Diagnose ist keine handelbare Portfoliorendite.

## WT295–300 · Unsicherheit und Nachrechnung

Für jede fehlende Viertelstunde kann ein Signal nur bei erfüllten Marktbedingungen auftreten. Für jede solche Stelle werden beide Fälle weitergerechnet. Bei gleichem Belegungsende sind alle zukünftigen Möglichkeiten identisch. Positive Faktoren erhalten die Reihenfolge der Endwerte. Daher genügen je Zustand beide Extremwerte pro Kennzahl. Beim Verhältnis zweier Endvermögen werden beide Belegungsenden und eine gemeinsame Entscheidung über jedes unbekannte Signal verwendet. Ein Verhältnis über 1 begünstigt die Alternative. Für den Paarmittelwert wird auch die Zahl der Basiseinstiege im Zustand gespeichert.

Die Grenzen sind bedingt auf korrekte vorhandene Daten und das Ausführungsmodell. Sie sind keine Konfidenzintervalle. Einzelne Minima und Maxima können aus verschiedenen Verläufen stammen. Monatswerte normieren jeweils auf 150 und verwenden die fortgeschriebene Belegung. Zuordnung nach Kaskadenkerze einschließlich späterer Ausstiege. Monatsgrenzen dürfen nicht miteinander multipliziert werden.

Aus research/wt300 im vollständigen Projekt, Python 3.11 oder neuer ohne Optimierungsflag

```sh
python -m unittest discover
python replay300.py
```

Der zweite Befehl berechnet die Portfolios aus opportunities.csv neu. Für eine separate Rohdatenprüfung in einer Arbeitskopie mit Netz und nach den Abrufbedingungen des Anbieters

```sh
python -m pip install pyarrow==22.0.0 zstandard==0.25.0
python inputs300.py
for m in 6 7 8 9
do
  python archive300.py "$m"
done
python compare300.py
python audit300.py
```

Neue Abrufe können vom historischen Stand abweichen. Vor einem Vergleich die Hashes und Fehler in coverage.csv und sources.json prüfen. Bei lokal vorhandener WT270-Kontextdatei läuft zusätzlich die Regression auf Oktober und November.
