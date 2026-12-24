# M14.96–100 · Was trägt der Einstieg an Tag 30?

**Entscheidung M14.100 — kein zusätzlicher Vorwärtstest.** Feste 250 USDT an Tag 30 bleiben die Vergleichsregel. Der Liquiditätsfilter übersteht den ersten kombinierten Stress nur knapp. Keine Variante übersteht den zweiten. Kein Eingriff in Konten, Zeitpläne oder Strategien. 2027 bleibt reserviert.

[Gesamtaudit M14.01–95](audit.md) · [Vorabplan #2462](https://github.com/Achi1984/meridian/issues/2462) · [Claude #2463](https://github.com/Achi1984/meridian/issues/2463) · [Öffentliche Archivdaten](https://github.com/Achi1984/meridian/actions/runs/51662546911) · [Zusammenfassung](summary.csv) · [78 Kontoläufe](results.csv)

## M14.96 · Gleiche 500 Einstiege und Austrittsstunden

Je 5.000 USDT, vier Plätze. Gewinn nach Kosten und Funding in USDT. DD bezeichnet den größten stündlich gemessenen Rückgang vom bisherigen Höchststand. Stress schließt Einstiege 2025 aus, verdoppelt Gebühren samt modellierter Slippage von 7 auf 14 Basispunkte je Seite und zieht die fünf besten verbleibenden positiven Einstiegswochen ab. Stress+ belastet Stoppkäufe zusätzlich mit 50 Basispunkten. Die Wochen werden je Variante ab Montag UTC neu bestimmt und ohne Nachbelegung abgezogen.

| D30 und Journal | Trades | Netto | DD % | 2× Kosten | Ohne 2025 | Stress | Stress+ |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Fix](fixed.csv) |500|1772,67|10,08|1673,63|643,28|−185,27|−352,75|
| [Variabel](variable.csv) |500|1353,48|10,78|1259,66|543,02|−314,06|−463,03|
| [Squeeze-Veto](guard.csv) |431|961,13|11,66|877,67|515,33|−235,83|−380,07|
| [Liquidität](liquid.csv) |361|1609,46|12,18|1540,26|738,29|5,99|−116,17|

Variabel repliziert M14.95 mit 125–500 USDT je nach Schwankung der sieben vorangegangenen Tagesrenditen bis D−1. Im Schnitt 224,41 USDT. Ein Teil des Abstands erklärt sich durch das kleinere Nominal. Nachträgliche Größenkontrolle bei gleicher Belegung und linearer Skalierung der festen Position auf 224,41 ergibt rund 1.591 USDT. Das ist keine neue Strategie. Die beiden Filter wurden einzeln auf die feste Regel angewandt.

## M14.97 · Was die Warnungen erkennen

[Signale vor Einstieg](flags.csv) auf 549 vollständigen Terminen. Mindestens drei von vier Merkmalen müssen zutreffen. Open D−1 höher als D−2, Umsatz D−2 größer als Mittel D−7 bis D−3, Open Interest am Vortag von 00 bis 23:45 UTC gestiegen, letzte Fundingrate des Vortags negativ. Fehlende Daten werden gesondert ausgelassen. Alle 549 Entscheidungen stimmen mit der unabhängigen Referenz überein.

Der Kursanstieg um mindestens 10 % im Hoch der ersten 24 Stunden ist ein Näherungswert. Er beweist keine erzwungene Eindeckung. Das Label verwendet die volle Kursstrecke unabhängig vom simulierten Ausstieg.

| Einstufung | Anstieg ≥10 % | Kein solcher Anstieg |
|---|---:|---:|
| Warnung |13|59|
| Keine Warnung |77|389|
| Daten fehlen |1|10|

13 von 90 erkennbaren Fällen wurden gewarnt. 18,1 % der Warnungen trafen gegenüber 16,5 % der nicht gewarnten Termine. Unter den 500 Basis-Trades hatten 66 eine Warnung. Diese trugen netto +850,34 bei, darunter 35 Gewinner. [Kontowechsel](changes.csv) einschließlich fehlender Daten und veränderter Platzbelegung entfernen 80 Trades mit +929,32 netto. Elf neue Trades bringen +117,78. Die Sperre kostet somit 811,54 USDT.

## M14.98 · Liquidität und verfügbare Ausführungshinweise

Mindestens 10 Mio. USDT mittlerer Tagesumsatz D−6 bis D−2 und je 25.000 USDT in 1 % Abstand auf beiden Buchseiten beim letzten verfügbaren Snapshot des Vortags. 388 Termine erfüllen beides. Die Tiefe kann bis zum Einstieg veralten. Die übrigen 161 umfassen auch fehlende Buchdaten.

[Erste Minute](execution.csv) misst 10.000 × (1 − gehandelter Minuten-VWAP / Open). Positive Werte bedeuten einen schlechteren Verkauf als zum Open. 548 von 549 Zeitpunkten sind messbar. Das 95. Perzentil beträgt mit bestandener Prüfung 36,44 Basispunkte und bei den übrigen messbaren Terminen 35,13. Das zeigt keinen klaren Vorteil bei ungünstigen Preisbewegungen. VWAP ist weder ein eigener Fill noch ein gemessener Spread. Die Messung nach Einstieg beeinflusst keine Auswahl.

## M14.99 · Trägt der Befund an anderen Tagen?

[Abdeckung](coverage.csv) nach erstem archivierten USD-M-Handelstag, kein Tokenalter. Nominal 250 USDT. Separate Konten, die sich zeitlich und bei den Coins überschneiden. Der zweite Vergleich verwendet ausschließlich 525 an allen fünf Tagen vollständig beobachtete Kontrakte. Die Platzbelegung variiert.

| Tag | Gesamtnetto | Netto bei gemeinsamen Symbolen | Stress+ bei gemeinsamen Symbolen |
|---|---:|---:|---:|
| [21](age21.csv) |1082,64|1055,31|−774,64|
| [28](age28.csv) |751,98|883,45|−676,29|
| [30](fixed.csv) |1772,67|1745,75|−334,52|
| [35](age35.csv) |1038,58|802,97|−458,83|
| [42](age42.csv) |707,42|472,78|−788,61|

Die Grundrichtung ist an allen Tagen positiv. Der Vorsprung von D30 ist explorativ. Alter wurde bereits anhand derselben Historie ausgewählt. Die gemeinsame Stichprobe bevorzugt überlebende Kontrakte. Es gibt keinen unabhängigen Nachweis für die Wahl des exakten Tags.

## Prüfweg und Grenzen

Dezember 2021 bis November 2026 UTC. [Kontomodell](../m1495/README.md) mit 10-%-Nettostopp, maximal 120 Stunden, Vorumsatz als Platzpriorität, Kapitalprüfung und Funding bis inklusive Austrittszeit. Stundenkerzen können Ausführungen innerhalb einer Stunde, Markteinfluss und Liquidationen nicht rekonstruieren. Vorab bekannte Datenvollständigkeit ist eine retrospektive Einschränkung. Keine Live- oder Paper-Freigabe.

Im Ordner mit Python 3.11+, pandas und numpy. Für EXTRA, LATE und HOUR gelten die Datenverzeichnisse aus M14.95. EXTRA enthält zusätzlich select30.py und noncrypto.txt aus #2329. jobs.csv ist eingefroren. Für ARCHIVE fetch100.py mit Argument 0 bis 7 separat ausführen und die acht JSONL-Dateien gegen archive.sha256 prüfen. Änderungen an historischen Archiven können Abweichungen erzeugen.

    python run100.py EXTRA LATE HOUR ARCHIVE
    python -m unittest discover

Die Tests der gespeicherten Tabellen benötigen keine Roharchive. Als nächster unabhängiger Vergleich bietet sich die eingefrorene Regel auf einer zweiten Börse mit deren eigener Listinghistorie und Kosten vor 2027 an. Marktüberlappungen separat ausweisen.
