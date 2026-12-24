# M14.41–45 · Was erklärt den Unterschied zwischen den Perioden?

Historische Long-Analyse nach #2429 auf #2428. Unabhängige Berechnung des Scores aus #2430. Kein Eingriff in Handelsdienste, keine Freigabe. Letzter Monat November 2026. 2027 bleibt gesperrt.

## Reproduktion

Python 3.11+, Archive gemäß ../m1440/README.md einschließlich cross.py in ../m1440/separate vorbereiten. Hier ausführen:

    python walk.py ../m1440/raw ../m1415/raw ../m1440/separate/raw
    python diagnose.py events.csv
    python robust.py
    python -m unittest discover
    python -m unittest discover -s check1445

events.csv ist ein lokales Zwischenprodukt. Handelsmodell und Korbzuordnung wie in trial40.py. Alle Beträge in USDT. Die Körbe old (12) und new (6) haben jeweils 5.000 Startkapital einschließlich 1.000 Reserve. Modellkosten 7 bzw. 14 Basispunkte je Seite, Funding separat mit Vorzeichen. Ergebnisse hängen von der Reihenfolge belegter Plätze ab.

## Ergebnisse und Grenzen

1. **M14.41** diagnostics.csv vergleicht 2022–24 und 2025–Nov 2026 mit Neustart im Januar 2025. Unter vollständigem Konfliktveto fiel das Kursergebnis der gebuchten Trades im ersten Zeitraum bereits vor Kosten negativ aus (old −845,36, new −543,40). Später lagen beide im Plus (+2.122,21 und +1.196,25). Im alten Korb stieg die Netto-Trefferquote von 35,4 auf 40,6 Prozent. Verluste ab 30 USDT fielen von 14,4 auf 9,6 Prozent der Trades. common.csv simuliert die Konten ausschließlich mit durchgehend verfügbaren Coins neu, einschließlich nachrückender Trades. Auch dort wechselt das Vorzeichen. Die rückblickende Auswahl vollständiger Historien dient allein der Sensitivitätsprüfung.
2. **M14.42** Je ein Punkt für positive BTC-Rendite über 24 Stunden, BTC-Volatilität höchstens 5 Prozent (Wurzel der Summe von 96 quadrierten 15-Minuten-Logrenditen), mindestens die Hälfte der verfügbaren Korbwerte mit positiver Tagesrendite und mindestens 1 Mio. USDT Coin-Umsatz in der letzten Stunde. Nur abgeschlossene Kerzen vor dem Einstieg. Jede Berechnung wird gegen check1445 geprüft.
3. **M14.43** base nimmt Long-Signale ohne Veto, veto sperrt gleichzeitige Short-Signale. points verlangt zusätzlich mindestens drei Punkte. pause verwendet stattdessen pro Punktzahl ausschließlich abgeschlossene konfliktfreie hypothetische Signale früherer Monate bei 7 bp und 1.000 Nominalwert, unabhängig von Kontobelegung und früheren Pausen. Sperre für den Folgemonat bei mindestens 30 Signalen in mindestens acht ISO-Wochen und Mittelwert plus 1,645 wochengeclusterten Standardfehlern unter null. Entscheidungen in decisions.csv. Die Grenze ist eine Heuristik bei wiederholter Prüfung.
4. **M14.44** liquidity.csv teilt nach den 2022 ermittelten Medianen je Korb. Amihud ist der Median der absoluten 15-Minuten-Rendite je Million Umsatz über 96 Kerzen mit Ausschluss ungültiger Nenner. Der Zusammenhang unterscheidet sich nach Korb. Umsatz und Preiswirkung ersetzen keine Orderbuchdaten.
5. **M14.45** 2022 Anlauf, danach 47 Monate fortlaufend ohne Neustart. results.csv, months.csv und weekly.csv zeigen Konten, Monate und Beiträge nach ISO-Einstiegswoche UTC inklusive Randwochen. ex5 zieht die fünf besten Wochen jeder Variante rechnerisch ab. Alle acht Kombinationen bei 7 bp verlieren dabei. points senkt den Nettoertrag gegenüber veto in beiden Körben. pause reduziert den Drawdown gegenüber veto, doch im neuen Korb übersteigt allein der Beitrag 2025 das gesamte Nettoergebnis.

Ergänzend nach dem Vorabplan prüft robust.py die Summen und zieht 10.000 Stichproben aus gepaarten wöchentlichen Differenzen pause minus veto bei 7 bp (zirkuläre Vierwochenblöcke, Seed 2429). robust.csv zeigt das 5. und 95. Perzentil der Summen. Beide Bereiche enthalten null. Centabweichungen entstehen durch Rundung. Das Verfahren simuliert weder neue Portfoliopfade noch eine erneute Schätzung der Pausen.

Die früheren Resultate waren bekannt. Die Auswahl der Coins und der Ausschluss lückenhafter ganzer Monate können die Ergebnisse verzerren. Der zeitliche Test ist keine unabhängige Bestätigung. Keine Parameteränderung aus dieser Auswertung.
