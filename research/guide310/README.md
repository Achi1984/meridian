# Guide310 · Verlustjahr 2025, Warnungen und vergleichbare Einsätze

**Keine Änderung am Handel.** [Prüfplan](PLAN.md) · [50 Einzelprüfungen](Ergebnisse.md) · [öffentlicher Archivlauf](https://github.com/Achi1984/meridian/actions/runs/53186655517)

## GT111–130 · Warum das Modell 2025 verlor

Unveränderte Fix-Auswahl aus [Guide260](../guide260), jährlicher Neustart mit 1.000 USDT, Einstiege Januar bis November mit nachlaufender Abrechnung. Je 100 USDT Nominal, höchstens 300 gleichzeitig. 11 bzw. 22 Basispunkte je Seite inklusive Slippage plus Funding. GT111–113 reproduzieren das Netto. Ab GT114 nur 2025. Gruppierungen überschneiden sich, besonders Long/Short, BTC-Zustand und frühe Stopps. Quartale zählen nach Einstieg, Q4 nur Oktober und November.

- 410 Einstiege ergaben −141,35 USDT. Der Marktbeitrag war mit −43,78 schon negativ. Funding kostete 7,49 und Ausführung 90,08. Bei WLD wurden +39,92 vor Kosten zu −10,21 netto.
- Trend verlor 116,83, davon Long 101,98. Die 30 Stopps innerhalb von 24 Stunden verloren 164,77, die übrigen 130 Trades erzielten +47,94. Der frühe Stopp ist erst hinterher bekannt. Ein vermeidbarer Verlust lässt sich daraus nicht ableiten.
- Bei BTC-Anstieg über 2 % in 168 Stunden verlor Trend 74,66, im spiegelbildlichen Rückgang 39,80. Die größte Belastung lag im ersten Halbjahr. ALGO 240 erhielt wegen der bestehenden Belegungsregeln keinen Platz.
- ex1, ex3 und ex10 entfernen maximal so viele positive Beiträge im jeweiligen Teil ohne neue Belegung. 2024 bleiben nach den drei besten +70,89, nach zehn −65,31. 2026 kippt +30,26 schon ohne den größten Gewinn auf −15,58.

## LF76–90 · Warnungen bei offenen Positionen

Die 1.701 unveränderten ALGO-120/240- und WLD-Modelltrades werden einzeln mit 100 USDT Nominal bewertet. Die Quellen werden separat getestet. Überschneidungen sind keine unabhängigen Fälle. Kein Neueinstieg und keine hypothetische Verwendung freier Mittel. Die N-Spalte enthält sämtliche Kandidaten, einschließlich Zeiträumen ohne direkte Meldungsabdeckung. Ein früherer Ausstieg zählt nur, wenn der erste Gegenalarm strikt nach Einstieg ein folgendes halbstündiges Kurs-Open strikt vor dem modellierten Ende erlaubt. Bei Shorts wird zurückgekauft. Kosten wie oben, Funding bis einschließlich Ausstieg am Open gemäß Guide260. Δ misst die Ergebnisänderung zum regulären Ausstieg, ex1 entfernt den besten positiven Unterschied. Intrabar-Ausführbarkeit und tatsächliche Meldelatenzen sind nicht nachgewiesen.

- BTC aus [Guide50](../guide50) und Coin aus öffentlichen Tardis-Daten an 33 Monatsersten. Liquidationsmeldungen samt Empfang innerhalb der ersten 15 Minuten, dominante Seite nach Nominal, mindestens drei verschiedene Sekunden binnen 60 Sekunden, sinkendes Open Interest von Minute 05 bis 15. 218 BTC-, 20 ALGO- und 108 WLD-Warnungen. Ausgang ab Minute 30. Nur WLD hatte Überschneidungen mit einem früheren Ausstieg. BTC-Warnungen ergaben −4,56 und eigene Meldungen −7,03 USDT.
- Proxy separat über alle 33 Monate. 1.237 BTC-Stunden mit absoluter Bewegung ab 1 % zwischen Open und Close. Für drei fehlte der OI-Vergleich. 674 mit fallendem OI zwischen Minute 05 und 55. Warnung am Stundenschluss, Ausstieg frühestens 30 Minuten danach. Das ist kein Nachweis einer Zwangsliquidation. Insgesamt +5,98, ohne besten Fall −4,02. Nur bei WLD bleibt der Teilbefund positiv mit +17,75 bzw. +11,28 ohne besten Fall. Bei 40 Fällen und mehreren Vergleichen bleibt das explorativ.

## PF76–90 · ALGO 120 und WLD

Die Binance-Übertragung aus Guide260 wird ohne ALGO 240 oder Trend untersucht. Annahmen bleiben 1.000 USDT Start, keine Wiederanlage. A120 und WLD allein je 100, 1:1 je 100 und 2:1 je 100 für ALGO bzw. 50 für WLD pro Einstieg. Das sind keine konstanten jährlichen Kapitalquoten. Kelly übernimmt je Strategie die Guide260-Viertelformel ab 30 strikt vorher abgeschlossenen Signalen, geschrumpft und auf 100 USDT begrenzt. Jährlicher Neustart. Je Coin höchstens eine Position.

Summe ist der kumulierte Einstiegsnominalwert, Roh der Gewinn in USDT. Für Gleich werden die fünf Varianten pro Jahr auf die kleinste Nominalsumme heruntergerechnet. Diese Größe steht erst im Nachhinein fest. Gleich2× verdoppelt Kosten bei unveränderten Gewichten. ex3 entfernt die drei besten Gewinne ohne Neuskalierung. Zeitgleich skaliert stattdessen auf das kleinste Produktbudget aus Nominalwert und Haltedauer in USDT-Stunden. Nneu und Roh2×neu zeigen separat die bei doppelten Kosten neu berechneten Gewichte ohne Angleichung. Kelly 2024 hat dann keine Einsätze, weshalb dieser Lauf keinen sinnvollen gemeinsamen positiven Nenner liefert. Gleicher Umsatz oder gleiche Kapitalbindung garantiert kein gleiches Verlustrisiko.

Bei gleicher Nominalsumme lag Kelly in allen drei Jahren hinten. 2025 verlor jede Variante. 2026 blieben für ALGO 120 bei doppelten Kosten +2,81 USDT, bei normalen Kosten ohne die drei besten −6,95. Die 2:1-Kombination erzielte bei normalen Kosten +7,09 und ohne die drei besten +1,22. Unter Kostenstress fiel sie auf −6,55. Kein belastbarer Sieger.

## Reproduktion mit Python 3.12

Im Ordner guide310 mit den unveränderten Geschwisterordnern aus dem Repository ausführen.

```sh
python -m unittest -v
python study310.py > Ergebnisse.md
```

Der lokale Lauf nutzt [Ereignisse und Archivprüfsummen](archives.json) und [Preis- und Fundingpunkte](prices.csv). Zum Neuaufbau in einer Arbeitskopie die drei part-Dateien nach Guide260 in dessen Ordner erzeugen. Hier fetch310.py für 2024, 2025, 2026 ausführen und die Standardausgabe jeweils in part2024, part2025 und part2026 ablegen. Dann python prepare310.py ausführen und beide Dateien mit dem gespeicherten Stand vergleichen.

Optional für cross310.py die Implementierung aus [Claude #3673](https://github.com/Achi1984/meridian/actions/runs/53186584468) als equal_ref.py und [Copilot #3675](https://github.com/Achi1984/meridian/blob/00ba48573e0e271554c5b94c0c4accc94404173d/research/guide310-copilot/alert_ref.py) als alert_ref.py ablegen. Geprüft wurden 30 Skalierungen und 5.103 Alarmzeitentscheidungen. Die Gegenrechnungen betreffen diese Funktionen.
