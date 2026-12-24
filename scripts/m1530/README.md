# M15.26–30 · Warnung vor Gegenbewegungen

**Entscheidung vom 24.12.2026** · Keine Freigabe. Die kombinierte Warnung reduziert den maximalen Rückgang in beiden Gruppen. Nur bei abweichenden Listingtagen steigt der Gesamtgewinn. In keiner Gruppe bleibt nach Entfernen der fünf besten Wochen ein Gewinn dieser Variante. Alle Konten sind historische Simulationen bis November 2026. 2027 ist reserviert.

[Vorabplan #2480](https://github.com/Achi1984/meridian/issues/2480) · [Claude #2481](https://github.com/Achi1984/meridian/issues/2481) · [Archivlauf](https://github.com/Achi1984/meridian/actions/runs/51667021134) · [Vergleich](summary.csv) · [144 Läufe](runs.csv)

## M15.26 · Wann steigt das Open Interest?

Hauptgruppe mit gleichem Listingtag auf Binance und OKX. Short bei D29 unter D1, OKX-Einstieg über die Geldseite am Binance-Tag 30. Je Konto 5.000 USDT, vier Plätze à 250, 10 % Nettostopp, maximal 120 Stunden. Konstantes Anfangsrisiko pro Trade, unterschiedliche Auslastung. Gebühren und modellierte Slippage zusammen 7 Basispunkte je Seite, Funding wie in [M15.20](../m1520/README.md).

| Regel | Trades | Netto USDT | Max. Rückgang | Ohne Top 5 | Kombinierter Stress |
|---|---:|---:|---:|---:|---:|
| Referenz |47|424,64|3,80 %|−29,11|−100,34|
| 6 h |22|204,52|2,54 %|−98,79|−100,94|
| 24 h |25|350,94|2,17 %|6,24|−61,76|
| 72 h |22|269,92|2,46 %|−39,36|−13,28|
| 24 und 72 h |17|216,34|2,19 %|−75,57|−31,32|
| Warnung M15.27 |47|412,88|2,64 %|−44,52|−134,78|
| Eigene Liquidität |6|−9,39|1,55 %|−91,46|−16,82|
| Halber Ausstieg |47|311,82|3,15 %|−27,84|−100,36|
| Alle vier Regeln |2|−28,16|0,72 %|−28,16|−3,51|

Gemessen am Binance-Kontraktbestand 15 Minuten vor Einstieg gegenüber dem exakten früheren Zeitpunkt. Das 24h-Fenster reproduziert im Hauptkonto das Ergebnis von M15.21 (23 h 45 min). Die zweite Bedingung entfernt acht Trades und kostet netto 134,60 USDT. Das 97,5%-Intervall der wöchentlichen Differenz zur Referenz reicht für die Doppelbedingung von −2,89 bis +0,82 USDT.

## M15.27 · Was sagt die erste Warnung voraus?

Bei mindestens 5 % Kursanstieg in drei Stunden, fallendem OI über drei Stunden und zuletzt gemeldetem OKX-Funding von höchstens null wird am folgenden Stundenopen geschlossen. OI jeweils zur vorangegangenen Minute 45, Signal ab Stunde vier. Ein früherer Stopp oder eine Eröffnungslücke durch den Stopp hat Vorrang. Prüfung der ersten Warnung vor der ursprünglichen Stoppstunde mit mindestens zwölf Stunden Restzeit. Als Treffer zählt ein Referenzstopp ab Warnstunde bis ausschließlich Stunde +12. Keine direkten Liquidationsdaten.

| Regel | Gleicher Tag, Stopps / Warnungen | Abweichender Tag, Stopps / Warnungen |
|---|---:|---:|
| Preis allein ab Stunde 3 |5 / 23|13 / 42|
| Preis und OI |0 / 14|6 / 26|
| Preis, OI und Funding |0 / 8|3 / 13|

[Warnungen](warnings.csv) · [Einzeltrades](trades.csv). Die acht Ausstiege der Hauptgruppe verbessern etwa HUMA um 28,34 USDT, verschlechtern W um 34,42. Netto −11,75 gegenüber der Referenz, Intervall je Woche −0,53 bis +0,42. Bei den 65 anderen Kontrakten steigt das Netto von 81,37 auf 313,93 und der Rückgang sinkt von 6,86 % auf 3,95 %. Das Intervall dort liegt bei +0,12 bis +2,06 pro Woche. Die reine Preisregel erzielt in dieser Gruppe 379,37, in der Hauptgruppe nur 227,29. Unterschiede zwischen Gruppen sind keine nachträgliche Handelsregel.

## M15.28 und M15.29

D29-Umsatz und kleinere Buchseite innerhalb 1 % jeweils mindestens auf dem eigenen Median D24–28. Nur sechs bzw. zwölf Trades, netto −9,39 bzw. −1,70 USDT. Alternativ wird nach 10 % Kursgewinn auf Stundenopen die Hälfte am nächsten Open geschlossen. Der Rest behält Stopp und Laufzeit. Getrennte Kosten, Funding und Bewertung beider Hälften. Im zweiten Konto ergeben sich +85,90 gegenüber +81,37 USDT.

## M15.30 · Aussagekraft und Nachbau

Beide Gruppen haben getrennte Coins, aber gemeinsame Marktphasen und eine bekannte Historie. Kein unabhängiger Bestätigungstest. 5.000 gepaarte zirkuläre Vierwochenblöcke über 262 Kalenderwochen einschließlich Leerwochen, Seed 1520. 97,5 % pro Hauptfrage in der Hauptgruppe, übrige Vergleiche explorativ. Stress entfernt Einstiege 2025, verdoppelt Kosten, belastet Stopps zusätzlich mit 50 Basispunkten und entfernt die fünf besten positiven UTC-Einstiegswochen ohne Nachbelegung. Für die Warnung in der zweiten Gruppe verbleiben −314,44 USDT. Die geforderten positiven Untergrenzen und Stresswerte werden nicht durchgehend erreicht.

[Signaldaten](signals.csv) enthalten OI- und Liquiditätsänderungen als Dezimalbrüche. Fehlend sind ME 6h, PYTH 72h, GPRO in der alten OI-Messung und ZKP Buchhistorie. Verfügbare OI-Stundenpaare für die Warnung über die volle mögliche Laufzeit 5.448 von 5.452 und 7.405 von 7.540. Fehlende Werte sperren die jeweilige Bedingung. Die Buch- und Archivverfügbarkeit begrenzt die Stichprobe. Claude prüft drei Fenster je Termin einschließlich fehlender Werte.

Mit Python, NumPy und pandas aus scripts/m1530. Wie M15.25 die acht days-Dateien im Elternverzeichnis, das OKX-Archiv M15.10 und die benachbarten Studien verwenden. In einem separaten Ordner mit jobs.csv und fetch30.py die Indizes 0 bis 7 ausführen und dort die SHA-256-Werte gegen archive.sha256 prüfen. Der separate Erfassungszweig enthält den einmaligen GitHub-Workflow.

    python run30.py .. ../raw1510 ../raw1530
    python -m unittest discover
