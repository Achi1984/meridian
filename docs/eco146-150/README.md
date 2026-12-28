# Meridian · ECO146–150 · 28.12.2026

**Entscheidung** Keine Ausweitung und keine Finanzierung zusätzlicher Dienste. Dezember ist ausschließlich Diagnose bestehender Paperbuchungen. Entwicklung endet am 30.11.2026. M19.183 und die Sperre 2027 bleiben unangetastet.

## ECO146 · ALGO 240

v12-algo-240/state.json Blob 228fd46ab317c9e9da3fbcc7fd22d55dad440a15. Journal bis 12:30 Uhr Wien. Im Vergleich mit b9cf035d3fbfcf36a8d2b63b8062ebbe08100a03 änderte sich nur state.json. delta.json ist eine abgeleitete leere Ereignisliste. Die Bestandsprüfung gegen den 12-Uhr-Stand findet dieselbe Position seit 10:15 Uhr, unverändert vier Abschlüsse mit +46,21 USDT und bewertet insgesamt +56,78 USDT. Der fünfte Gewinn oder Verlust bleibt unbekannt. Die Zeit 14:15 Uhr beschreibt den Modellkurs. Die vollständige Kerze ist nach dem Puffer frühestens 14:31:30 verarbeitbar. Keine automatische Nachprüfung eingerichtet.

Nach Buchung den ersten Folgestand mit exakt einem zusätzlichen Exit sowie zugehörige Ereignisse in einer Paketkopie separat mit end140/receipt.py gegen raw140/algo.json prüfen. Exitpreis und Funding erfordern unabhängige Belege. Ein Paperbeleg bestätigt keine Füllung.

## ECO147 · Vergleich der vier abgeschlossenen Fälle

| Fall | Paper netto USDT | L2-Nachrechnung netto USDT |
|---|---:|---:|
| 1 | +10,40 | ausgeschlossen |
| 2 | +19,01 | +22,36 |
| 3 | +27,62 | +32,32 |
| 4 | −10,83 | −4,60 |
| Gleiche drei Fälle | +35,81 | +50,09 |

Der erste Einstieg kostet einschließlich Gebühr 1.005,40 USDT bei 1.000 USDT Budget. Keine nachträgliche Größenänderung oder Nullsetzung. Kein gemeinsames Ergebnis für alle vier Fälle. Keine Aussage über echte Ausführbarkeit. Eingabe ist die unabhängige ECO130-Rekonstruktion verify130/books.json. Die Rechnung prüft zeitliche Zuordnung, Beträge, Gebühren und Budget neu. Sie rekonstruiert die ursprüngliche Tiefe nicht erneut. Dafür sind die separat archivierten OKX-Tagesdateien erforderlich.

## ECO148 · Verlustquellen

21 getrennte V12-Konten im fixierten ECO135-Auszug. 74 Abschlüsse zu 37 Coin-Einstiegszeiten. Nur realisierte Werte. Kursbeitrag −554,46 USDT, Aufwand für Gebühren 89,23, Fundinggutschrift 1,72. Zusammen −641,97. Von 47 negativen Abschlüssen hatte nur einer positives Brutto. Die drei größten Verlustgruppen mit Einstieg am 22.12. umfassen ENA um 23:45 mit vier Abschlüssen und −207,26, ICP um 23:45 mit fünf und −177,06 sowie ETC um 23:30 mit vier und −132,78. Zusammen −517,10 oder 46,47 % der Summe negativer Abschlüsse von 1.112,72 USDT.

Größter Kontobeitrag v12-maker108 mit −222,82 USDT. Konto-, Zeit- und Coinansichten enthalten dieselben Buchungen. Nicht addieren. Die Konzentration ist belegt. Ein gemeinsamer Marktauslöser, eine vermiedene Verlusthöhe oder eine Portfoliorendite sind daraus nicht bestimmbar. Die 48 Abschlüsse mit mehrfacher Coin-Einstiegszeit ergeben −454,38, die 26 Einzelbuchungen −187,59. Keine nachträgliche Strategieauswahl.

audit.py rekonstruiert den Bruttowert aus Netto und Kosten und prüft das Journal über recheck.py. independent.py berechnet aus Stückzahl, Preisen und Kosten separat. Alle Gruppen werden bis auf 0,00000001 USDT verglichen. trades150.csv enthält einen Quellverweis pro Abschluss. Zeitwerte sind Unix-Millisekunden, day ist das Wiener Ausstiegsdatum.

## ECO149 · Belastungstest

16 konkurrierende Reservierungen, hohe Fundingbelastung mit Verlustausstieg, Nachrichtenkonflikt, verspätete Teilfüllung und zwei beschädigte Datenbanken. Alle sechs Tests erfüllen ihre Erwartung. Zwei davon reproduzieren gezielt eine Schwäche. Fehlt im bisherigen Offline-Modell eine Belastung oder ein Ticket, kann die lokale Anzeige zu viel Budget ausweisen. Der neue separate Vergleich mit einer unveränderten Ereigniskopie erkennt beide Fälle. Kein Hinweis auf tatsächlichen Datenverlust. Keine automatische Sperre oder produktive Wiederherstellung. Der Abgleich setzt eine vollständige getrennte Kopie voraus und verwendet dieselbe Buchungslogik.

## ECO150 · Entscheidungen

| Bereich | Entscheidung | Bedingung für erneute Bewertung |
|---|---|---|
| ALGO 240 | Nur bestehende Beobachtung | Abschluss, zeitlich belegter Empfang, handelbare Menge und unabhängige Gebühren- und Fundingprüfung |
| Gemeinsames Budget | Nur offline | Getrenntes vollständiges Journal, geprüfte Wiederherstellung und Sperre bei Abweichung vor neuer Reservierung |
| Weitere Bots und Datenkäufe | Zurückstellen | Externe Abnahme und vollständiger Kostenvergleich gegen vorab festgelegten Vergleich bei gleichem Risiko |
| Echtgeld | Keine Freigabe | Alle bisherigen statistischen Hürden und ausdrückliche Entscheidung von Christoph |

## Reproduktion im privaten Paket

Python 3.11+ mit Zeitzonendaten. GitHub enthält Code und Methodik. Externe Freigaben sind offen.

    sha256sum --quiet -c SHA256SUMS
    python -B end140/test140.py
    python -B end145/test145.py
    python -B end150/stress.py
    python -B end150/independent.py | cmp - verify150/result.json
    python -B end150/audit.py | cmp - result150.json
    python -B end150/audit.py --csv | cmp - trades150.csv
