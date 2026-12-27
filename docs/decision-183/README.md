# M19.183 · Freigabe zurückgestellt · 27.12.2026

[Vorabplan](PLAN.md) · [38 Zuordnungen](TRACE.md) · [Versuchszählung](COUNT.md) · [178 Einzelbelege](definitions.csv) · [Eingabeprüfung](REPRO.md)

## Entscheidung

K bleibt offen. Der bestätigende Test ist bei bisheriger Frequenz kaum in einem Jahr durchführbar. Schon mit den 178 dokumentierten Prüfdefinitionen erfordert das bisherige Verfahren mindestens 202 geeignete Tage, davon 126 Siege. Die einseitige Wahrscheinlichkeit unter der Nullhypothese beträgt dann 0,00026665 und die Teststärke bei unabhängigen Tagen mit 65 % Gewinnchance 80,44 %. Das betrifft nur den Vorzeichentest. Exakte Bruchrechnung in ../prereg-20261227/design.py und unabhängig über scipy.stats.binom geprüft. Keine Verwendung von 178 als endgültigem K.

Die [vorhandene Kalenderübersicht](https://github.com/Achi1984/meridian/blob/9d6f5c220017f40c088cfe986f25ee517a26d1c1/research/m23/annual.csv) dokumentiert für die Rotation 59, 88, 91, 45 und 39 Einstiege von 2022 bis November 2026. Nur Frequenzvergleich, keine Neuberechnung. Kein erfasstes Jahr erreicht die benötigte Größenordnung. Keine Lockerung und keine Verlängerung. Ergebnisse der Frühperiode schließen eine Kapitalfreigabe ohnehin aus.

## Reproduktion des vorhandenen Audits

Die ursprüngliche unabhängige Gegenrechnung m19183.py wurde unverändert am privaten ZIP v2 wiederholt. Python 3.12.16, NumPy 2.3.5 und pandas 2.2.3. replay.py akzeptiert nur den exakten Archivhash und vergleicht Anzahl und Netto mit [scores195.csv](https://github.com/Achi1984/meridian/blob/76be224287752ed6dc916646055039dbab9f281a/scripts/m19100/scores195.csv) sowie das vollständige Protokoll mit dem vorigen Audit. Keine neuen Modellläufe oder anderen Seeds. Vier identische Ergebnisse auf weniger als 0,000001 USDT genau, [Protokoll](replay.txt) bytegleich. 181 bzw. 249 Einträge einschließlich ALGO je Kostenfall. Der Zufallsvergleich im früheren Audit ist keine nachträgliche Bestätigung des Vorabplans. Der ältere ALGO-Bestand enthält vorselektierte Pfade. Einzelne Orders, Ausführbarkeit und historische Datenverfügbarkeit sind mit dieser Übereinstimmung allein nicht abgenommen.

```sh
sha256sum -c SHA256SUMS
python3 -m unittest -q test_review
python3 replay.py "$ARCHIV_ZIP" > /tmp/meridian183_check.txt
diff -u replay.txt /tmp/meridian183_check.txt
```

Offen sind die ursprünglichen Belege für MA03 und MA05, vollständige interne Versuchslisten, die stichtagskonforme Trennung der Eingaben und eine unabhängige Einzelprüfung. Kein Zugriff auf 2027, keine Aktivierung oder Orderverbindung.
