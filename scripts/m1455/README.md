# M14.51–55 · Längere Gewinner und verdrängte Einstiege

Vorabplan #2435, unabhängige Ausstiegsprüfung #2436, Grundlage #2434. Ausschließlich historische Simulation der bekannten Daten Januar 2023 bis November 2026. Keine Anbindung an Bots, keine Freigabe. 2027 bleibt gesperrt.

## Entscheidung

Die 4h/8h-Basis behalten. Weder die Verlängerung noch die zusätzliche Gewinnsicherung übertrifft sie im Kontovergleich bei 7 bp je Seite. Beide Korbvergleiche beruhen auf vorbekannter Historie. Kein statistisch gesicherter Vorteil oder Nachteil. Keine der getesteten Varianten bleibt ohne ihre fünf stärksten Wochen positiv.

**M14.51** Die fünf stärksten Wochen liefern im ursprünglichen Korb 1.714,49 USDT aus 39 Trades und im zweiten 955,08 aus 30 Trades. Einzig KW 41/2025 kommt in beiden Top-Fünf-Listen vor. Median der Trades pro Woche 7 bzw. 5 gegenüber 3 bzw. 2 in Verlustwochen. Der Median des Stundenumsatzes vor Einstieg ist in beiden Topgruppen höher (40,69 vs. 35,58 Mio. und 20,95 vs. 18,74 Mio. USDT). Der BTC-Verlauf der Vorwoche ist im Median stärker, im zweiten Korb liegen aber auch zwei Topwochen nach negativen BTC-Wochen. Marktbreite und Funding liefern kein einheitliches Bild. Die Anzahl abgeschlossener Trades ist bei Wochenbeginn unbekannt. Die Auswahl der Extremwochen nach Ertrag begünstigt aktive Wochen. Keine dieser Beschreibungen wurde als Signal verwendet.

**M14.52/53** Nach vier Stunden wird wie bisher verkauft, falls der letzte Schlusskurs den Einstieg oder den Schluss eine Stunde zuvor nicht übertrifft. Die Basis verkauft spätestens nach acht Stunden. extend prüft nach acht Stunden erneut und hält sonst bis 16 Stunden. trail steigt zusätzlich ab Stunde acht aus, wenn ein Schlusskurs mindestens 2 Prozent unter dem höchsten Schluss seit Einstieg liegt. Ausführung jeweils am nächsten 15-Minuten-Open, spätestens am letzten Open des Monats. Kein garantierter Stopkurs.

- matched.csv ändert nur den Ausstieg bei identischen Einstiegen und Beträgen. Die hypothetischen Trades dürfen sich überlappen. Im ersten Korb verliert extend so 277,67 USDT gegenüber der Basis. Im zweiten gewinnt es 170,70.
- bridge.csv erklärt nachträglich den Weg zum Kontoergebnis. Im zweiten Korb entfallen acht Einstiege, fünf wegen einer offenen Position im selben Coin. Mit verlängerter Haltedauer hätten die acht zusammen 312,70 USDT gebracht. Damit bleiben gegenüber der Basis −142,00 USDT. Bei trail kosten vier entfallene Einstiege 326,76 USDT. Die Spalten missed_delta, added_delta und resized_delta bewerten die Änderung gegenüber matched mit den Ausstiegen der jeweiligen Variante. Funding positiv bedeutet Zahlung. Rundungsdifferenzen sind möglich.
- paired.csv zeigt Unterschiede der tatsächlichen Kontosimulation zur Basis. 10.000 gepaarte zirkuläre Ziehungen von Vierwochenblöcken (Seed 2455), jeweils 206 Wochen, Perzentile 5 und 95. Alle vier Bereiche enthalten null. Keine Neuberechnung von Kontopfaden. Jahresaufteilung nach ISO-Einstiegswoche mit dem 1. Januar 2023 im Jahr 2023.

**M14.54/55** short nutzt das unabhängige Fehlausbruchsignal aus M14.30 mit gespiegeltem 4h/8h-Ausstieg. Im ersten Korb verbleiben vor Ausführungskosten 89,32 USDT Kursgewinn und 139,01 USDT Fundinggutschrift bei 4.179,18 USDT Ausführungskosten. Im zweiten Korb sind schon die Kursbewegungen negativ. mix verwendet die ursprüngliche Long-Basis pause und short, verwirft gleichzeitige Gegensignale im selben Coin und blockiert offene Coins. riskL und riskS sind Einzelkontrollen mit derselben Größenregel. Mix und Kontrollen begrenzen je Richtung auf zwei Positionen. Zielbetrag höchstens 1.000 USDT, bei positiver Volatilität zusätzlich höchstens 25 USDT geteilt durch die Wurzel der Summe der letzten 96 quadrierten 15-Minuten-Logrenditen. Das ist eine Volatilitätsskalierung, keine Verlustgrenze.

## Reproduktion

Python 3.11+, Vorbereitung wie ../m1450/README.md. In diesem Verzeichnis ausführen.

    python run55.py ../m1440/raw ../m1415/raw ../m1440/separate/raw
    python profile55.py
    python paired55.py
    python attribution.py ../m1440/raw ../m1415/raw ../m1440/separate/raw
    python -m unittest discover
    python -m unittest discover -s check1455

fills.csv ist ein lokales Zwischenprodukt. profile.csv nutzt die letzte im Monat vor Einstieg bekannte Fundingrate. Umsatz, realisierte BTC-Volatilität und Funding sind Mediane über gebuchte Einstiege. BTC-Vorwochenrendite und Anteil positiver Coins sind Mediane über Wochen. dominant_coin bezeichnet den betragsmäßig größten Nettobeitrag. Wochen ohne Ergebnis werden im Profil ausgeschlossen.

results.csv und weekly.csv enthalten je Korb (old zwölf, new sechs Coins) und Variante eigenständige Konten mit 5.000 USDT, davon 1.000 Reserve. Maximal vier Positionen à 1.000, bei Kapitalmangel kleiner, Korrelation vorzeichenbereinigt ab 0,8 gesperrt. Gebühren und Slippage zusammen 7 oder 14 Basispunkte je Seite, Funding separat. Bewertung an Viertelstundenöffnungen. ex5 und ex5trades ziehen die fünf besten ISO-Einstiegswochen bzw. Trades rechnerisch ab. Die Basis ist für jede Woche und beide Kostensätze mit M14.45 abgeglichen. Kleine Restorders sind im Modell möglich. Keine Mindestlots, Liquidationen, Intrabar-Ausführungen oder Orderbuchtiefe. Monatliche Datenlücken und rückblickend gewählte Universen begrenzen die Übertragbarkeit.
