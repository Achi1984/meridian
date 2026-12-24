# Meridian M13.31–35 · Prüfstand vom 24.12.2026

**Kein Konto besteht die statistischen Hürden.** Ein Tag-7-Schnitt verdient einen separaten Kontotest. Keine Freigabe, keine Anbindung an Paperbetrieb, Vorwärtstests oder Handel. Das Jahr 2027 ist gesperrt.

## M13.31 · Umfang

Plan #2362, eingefrorener Stand 9afff601eca6a4ca225c27ae18f64e77fa761888. Die Pfade in registry.csv und repeats.csv beziehen sich auf scripts/m13 dieses Stands. Erfasst sind die fünf vorab benannten Studien #2346, #2349, #2352, #2355 und #2359. 112 Reihen, davon 27 Wiederholungen mit identischer Stichprobengröße und Wochenfolge innerhalb der Familie (Toleranz 0,000001). 21 Konten, 56 Ereignisschnitte und 8 Paarvergleiche bleiben. Bei Paaren zählt n die Paare und jede Seite erhält ihre echte Einstiegswoche. Varianten der Kosten, Zeitsplits und Wiederholungen der Simulation zählen nicht als zusätzliche Ideen.

Die beiden gepaarten Abwärtsreihen an Tag 90 fallen im Datensatz mit der verfügbaren Stichprobe zusammen. Die Definitionen sind verschieden. Zählt man beide zusätzlich, steigt der kleinste korrigierte p-Wert auf 0,03915. Zählt man alle 112 Zeilen einschließlich bekannter Wiederholungen, liegt er bei 0,05040. Die Schlussfolgerung hängt vom Umfang der Testfamilie ab.

legacy.json übernimmt die zwölf Ergebnisbelege aus docs/strategy-lab/historical-trial-ledger-20261015.json. Zehn weisen eine PnL-Berechnung aus. Keine Hochrechnung auf eine vollständige Versuchszahl. Historische Vorstudien und andere Meridian-Serien sind außerhalb der Testfamilie. Die Korrektur erfasst daher nur den dokumentierten Ausschnitt.

## M13.32 · Verfahren und Grenzen

Netto je Einstiegswoche von Dezember 2021 bis einschließlich 30.11.2026 UTC, 262 Wochen mit Nullwochen. Kein wöchentlich markierter Kontowert. Einseitiger zentrierter zirkulärer Blockbootstrap, vier Wochen, 20.000 gemeinsame Ziehungen, Seed 1332. Holm über 85 p-Werte, zusätzlich deskriptives Wochen-t über 3 gemäß #2358. Fehlende Archive stoppen den Lauf, damit die Testfamilie nicht schrumpft. Alle Quellen der 112 Reihen lagen vor. Der Marker candidate bezeichnet nur die statistische Vorauswahl. Alle bisherigen Risiko- und Stressbedingungen bleiben gültig.

Tag 7 Short bei BTC-Veränderung von −5 bis +5 Prozent über D−31 bis D−1 ist der einzige Treffer. t 3,321, acht Überschreitungen, p mit Eins-Korrektur 9/20.001, Holm 0,03825. Schon drei zusätzliche Überschreitungen ergäben 0,0510. Wenige Extremziehungen, nur 75 belegte Wochen und nachträglich untersuchte Historie begrenzen die Aussage. Die Blocklänge erfasst längere Abhängigkeiten möglicherweise unzureichend. Keine unabhängige Bestätigung oder Gewinnprognose.

## M13.33 · Planung vor weiteren Tests

power.csv zeigt die benötigten unabhängigen Wochen bei 80 Prozent Teststärke, einseitig 5 Prozent mit Bonferroni und zusätzlicher t-Hürde. Effekt ist erwarteter Wochenmittelwert geteilt durch Wochenstandardabweichung. Bei 0,20 sind es 418 Wochen. Bei 52 Wochen wäre ein Effekt von 0,567 nötig. Abhängigkeit und seltene Einstiege erfordern eine eigene Planung. Vor neuen Tests n und Effekt vorab festlegen und plan(n, effect) aufrufen. Claude lieferte über #2363 die unabhängige Referenz in independent. Alle korrigierten p-Werte und fünf Planungsszenarien wurden abgeglichen.

## M13.34 · Gegenrechnung

day7.py rekonstruiert den Filter aus täglichen Eröffnungskursen und dem ersten beobachteten Handelstag des Kontrakts. 189 Fälle, 185 vollständig. Der Abgleich prüft auch die vier fehlenden Werte. Fünf Tage Haltedauer, je 100 USDT nominal, 10 Basispunkte pro Seite, Funding zum jeweiligen Markpreis. 131 positive Fälle. Summe +1.175,48 USDT, nach verdoppelten Handelskosten und Streichen der fünf stärksten Wochen noch +589,78. Der schlechteste Einzelwert liegt bei −65,90. Teilzeiträume siehe day7.csv. Das ist eine Summe hypothetischer Einzelpositionen ohne Kapitalgrenze, Intraday-Stopps, Liquidationssimulation oder gesicherte Ausführbarkeit. Kein Portfoliorenditewert. Vor jeder weiteren Bewertung Größenlimits, Gleichzeitigkeit, Squeeze-Risiko und Ausführung isoliert prüfen.

Die zweite unabhängige Implementierung reproduziert zusätzlich alle 514 Buchungen des gemeinsamen Kontos über zwei Kostensätze. Siehe rebuild.md. Beide Gegenrechnungen verwenden dasselbe historische Ausgangsmaterial.

## M13.35 · Private Auswertung

paper.py prüft einen lokalen Export von v12-winners140/report.json auf Doppelzählung, Kontogleichheit und Fundinglücken. Ausgabe per Umleitung in eine private CSV außerhalb von Git. Leere Felder sind unbekannt. Kosten und Funding werden nicht erneut vom gemeldeten Netto abgezogen. Paper, Forward und ältere Konten getrennt auswerten. Die private Ausgabe enthält zusätzlich zwei separat datierte Zeilen aus v12-volume176/Dashboard.md. Keine Summierung über Konten oder Schattenvergleiche.

## Wiederholung

Python ab 3.10 mit NumPy und pandas. Im Verzeichnis registry ausführen. Im übergeordneten Verzeichnis die acht days-Dateien und acht extra-Dateien laut risk/files.sha256 sowie events2329.csv aus den aneinandergefügten Teilen 00 bis 07 aus #2329 bereitstellen. Zusätzliche Eingaben der Kontorechnung stehen in rebuild.md.

    python -m unittest
    python -m unittest discover -s independent
    python register.py
    python day7.py
    python rebuild.py ..
    python paper.py /privat/report.json > /privat/auswertung.csv
