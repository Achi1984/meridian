# M15.56–60 · Short-Einstiege an Tag 7 und 30

24.12.2026 · [Vorabregeln #2498](https://github.com/Achi1984/meridian/issues/2498) · [Claude-Gegenrechnung #2499](https://github.com/Achi1984/meridian/issues/2499) · [Archivlauf](https://github.com/Achi1984/meridian/actions/runs/51676810900)

**M15.60 · Keine Freigabe.** Die Mischung mit Schutz ist erster Forschungskandidat. Die unabhängige Bestätigung fehlt. Dieselben 507 Kontrakte wurden wiederholt untersucht. Die geforderte Historie bis Tag 90 kann später ausgeschiedene Märkte benachteiligen und begrenzt den letzten Einstieg 2026 auf den 10. September. 2027 bleibt unangetastet.

## M15.56 · Was 2026 anders lief

[Aufteilung](year_profiles.csv) und [Zerlegung](year_effects.csv) der Referenz nach Einstiegsdatum. Im verfügbaren Gesamtzeitraum stehen 236 Trades und +1.209,20 USDT im Jahr 2025 nur 68 und +16,35 im Jahr 2026 gegenüber. Bei gleicher Kalenderdauer ergibt sich folgendes Bild.

| Januar bis August | Trades | Netto | Je Trade | Tag 7 | Tag 30 |
|---|---:|---:|---:|---:|---:|
| 2025 |151|343,09|2,27|173,70|169,39|
| 2026 |66|31,26|0,47|−70,31|101,56|

Von 311,83 USDT Rückgang entfallen rechnerisch 193,13 auf weniger Trades zum alten Durchschnitt und 118,70 auf weniger Netto je Trade bei neuer Anzahl. Tag 7 kippt bei nur 13 Trades. In BTC-Aufwärtsphasen fällt das Netto von +428,05 auf −56,69, in Abwärtsphasen von +140,61 auf −148,25. Seitwärts dreht es von −225,58 auf +236,19. Die Gruppen überlappen mit den Altersgruppen. Die Unterschiede begründen keine kausale Marktregel.

## M15.57 · Vorzeitige Ausstiege

Referenz wie M15.52 mit Umsatz Tag 5 mindestens Median Tag 1–4 für Tag 7, Tag 30 ungefiltert. Für 116 von 632 möglichen Einstiegen ist ein abweichender früher als der Einstieg bekannter OKX-Start dokumentiert. Ab Stunde 4 prüfen wir +5 % oder mehr in drei Stunden, fallendes Binance-OI über drei Stunden mit 15 Minuten Verzögerung und letztes vor dem Stundenbeginn abgerechnetes Funding ≤ 0. Bei fehlenden Werten schweigt die Warnung. 114 vollständige Fenster, zwei mit je zwei fehlenden Stunden. Ausstieg am nächsten Open, Stopp zuerst. [Mögliche Signale](eligibility.csv) können nach dem tatsächlichen Ausstieg liegen.

102 der 554 ausgeführten Trades sind prüfbar, 14 vorzeitige Ausstiege ergeben +333,79 USDT Differenz. Vier nachgerückte Trades kosten zusammen 13,05. [Einzelfälle](changes.csv). Das gepaarte 95-%-Intervall für den Mehrertrag pro Woche liegt bei +0,18 bis +2,63 USDT. Allein 2025 liefert +326,75 des gesamten Vorteils von +320,74. 2026 sinkt das Ergebnis auf −0,11. Ohne 2025 ist der Vorteil weg.

Für 109 gemeinsame Termine mit verwertbarem OKX-Buch fehlen sieben Fälle gegenüber der Vorauswahl (3 Archiv, 3 Snapshot, 1 Kontraktfaktor). Auf Binance steigt das Netto von 15,41 auf 332,43 und auf OKX von 33,75 auf 218,02 USDT. OKX verwendet eigene Preise, Buchverkauf und Funding, aber dasselbe Binance-OI. Das OKX-Intervall von −0,29 bis +1,92 je Woche umfasst null. Dieser Vergleich ist wegen Überschneidungen keine unabhängige Stichprobe.

## M15.58 und M15.59 · Konzentration und Umsatz

[48 Läufe](runs.csv) · [Gesamttabelle](summary.csv). Beträge in USDT. Einzelgewinner jeweils ohne Neubelegung entfernt. Die letzten drei Spalten vor dem Stress beziehen sich auf Trades.

| Variante | Netto | Max. Rückgang | ohne 5 | ohne 10 | ohne 20 | Gesamtstress |
|---|---:|---:|---:|---:|---:|---:|
| Referenz |2415,84|9,41 %|1682,30|1113,38|241,39|47,29|
| Schutz |2736,59|7,91 %|1979,56|1410,64|494,15|41,86|
| Alternativ Tag 7 |2272,08|10,22 %|1524,64|931,46|12,18|−53,67|
| Alternativ beide |1444,57|4,86 %|776,17|299,25|−361,78|178,98|

Alternativ muss der Medianumsatz Tag 4–5 mindestens dem von Tag 1–3 entsprechen, bei beiden Filtern zusätzlich Tag 22–28 mindestens Tag 1–21. Beide Filter zusammen scheitern trotz positivem Stress am Verlust ohne die 20 besten Trades. Beim Schutz bleiben rund 18 % des Nettogewinns übrig. Dieser Stresstest allein belegt keine statistische Stabilität.

## Reproduktion

5.000 USDT, vier gemeinsame Plätze à 250, Priorität wie M15.55, 120 Stunden oder 10 % Nettostopp, 7 Basispunkte je Seite. Gesamtstress kombiniert 14 Basispunkte, 50 zusätzliche Basispunkte bei Stopps, Ausschluss der Einstiege 2025 und anschließende Entfernung der fünf besten positiven UTC-Einstiegswochen. 5.000 gepaarte zirkuläre Vierwochenblöcke einschließlich Leerwochen, Seed 1520. Primär Schutz gegen Referenz. Kein Ausgleich für vorherige Forschungsrunden.

Daten aus M15.50 und M15.10 ergänzen. In einem separaten raw1560 mit jobs.csv und fetch60.py die Indizes 0 bis 7 mit python fetch60.py INDEX abrufen und gegen archive.sha256 prüfen. Danach aus scripts/m1560 mit NumPy und pandas ausführen.

    python run60.py .. ../raw85 ../raw90 ../raw1550 ../raw1510 ../raw1560
    python -m unittest discover
