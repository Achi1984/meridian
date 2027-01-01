# BTC231–240 · BTC-Rückgang während ALGO und DOT

Vorab #3726 auf #3716. Fester BTC20-Kalender Januar bis November 2022–26, UTC. Keine neue Signalwahl. Von 767 Terminen lösen 122 den früheren Ausstieg aus. Mit zusätzlichem 200-Tage-Filter sind es 46 von 289 ALGO-Terminen und 41 von 227 DOT-Terminen. Darunter sind unbesetzte Termine. #3727 trennt die tatsächlichen Modellfüllungen.

BTC231–234 verwenden die öffentlichen USD-M-Archive aus BTC180, BTC210 und BTC220 mit geprüften SHA256-Werten und Zeitachsen. Die BTC-Kerze zum Signal öffnet 16 Minuten vor dem geplanten Einstieg. Sie schließt eine Minute davor. Die folgenden sieben abgeschlossenen 15-Minuten-Kerzen werden der Reihe nach mit diesem Schluss verglichen.

BTC235–238. Ab 1 % Rückgang erstmals aussteigen. Eine Minute nach dem auslösenden Schluss wird die Eröffnung der Altcoin-Minute als Modellpreis verwendet. Das ergibt 15 bis 105 Minuten Haltedauer ab Einstieg, sonst 120. Funding nach Einstieg bis einschließlich Verkauf, bewertet zum jeweiligen Minutenbeginn. events.csv enthält beide Preis- und Fundingpfade. coverage.csv zählt Zeitpunkte vor Prüfung der Füllung. Keine erneute Belegung freigewordener Zeitfenster.

BTC239–240. Copilot #3730 bei d09492ae bestätigt alle 767 Ausstiegszeiten. Zwei lokale Tests, sieben Referenztests und identische Ergebnisdateien im zweiten Lauf. Kein Betriebseingriff.

Python 3.11+, pandas und curl. Erster Lauf lädt öffentliche Archive. Ab Branchwurzel ausführen.

```sh
cd research/btc231-240
python shock.py
python -m unittest
```

Optional mit exit_ref.py aus #3730 im Python-Pfad prüfen über `python -c 'from shock import run; from exit_ref import minutes; print(run(minutes))'`.
