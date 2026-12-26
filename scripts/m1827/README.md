# M18.27 · Warum 205 Shorts so unterschiedliche Ergebnisse lieferten

**Entscheidung am 26.12.2026 · Kein unveränderter Paper-Start.** Das stärkere Jahr erzielte mehr und höhere Einzelgewinne. Die mittlere absolute Gewinnrückgabe war nahezu gleich. Ein wiederholbarer Frühindikator für die besseren Trades ist nicht belegt.

[Vorabplan #2586](https://github.com/Achi1984/meridian/issues/2586) · [Datenbasis #2581](https://github.com/Achi1984/meridian/pull/2581) · [Vorgänger #2585](https://github.com/Achi1984/meridian/pull/2585) · [Claude-Auftrag #2587](https://github.com/Achi1984/meridian/issues/2587)

Nur isolierter Forschungsentwurf. Vor jedem Zugriff Datum in Europe/Vienna prüfen, ab 01.01.2027 ohne Auswertung abbrechen. Keine Daten aus 2027. Keine Änderung von Konten, Zeitplänen, Workflows, Bots, Strategie oder Orders.

## 1 · Gewinnunterschied von 201,45 USDT

M18.23 verkauft Altcoins nach 30-Tage-Verlusten ohne Hedge, wenn die 24h-Renditedifferenz ETH minus BTC gegenüber dem Vorfenster gestiegen ist. Originale M18.25-Simulation mit 1.000 USDT, drei Plätzen, normaler Kostenrate und alphabetischer Vergabe. Zuordnung zum Einstieg in UTC im fortlaufenden Konto 2024–26, keine jährlichen Neustarts. 2026 endet am 24. November für Einstiege. Bei gleichem Kalenderabschnitt bis 24. November bleiben 2025 noch 169,22 USDT aus 186 Trades gegenüber 20,59 aus 205 im Jahr 2026.

| Kennzahl | 2025 | 2026 |
|---|---:|---:|
| Gewinn / Verlust in Trades | 133 / 72 | 112 / 93 |
| Mittlerer Gewinn in USDT | 4,07 | 3,42 |
| Mittlerer Verlust in USDT | −4,44 | −3,90 |
| Summe Gewinntrades | 541,46 | 383,42 |
| Summe Verlusttrades | −319,42 | −362,84 |
| Kursgewinn brutto | 253,68 | 67,08 |
| Funding | −8,28 | −22,78 |
| Modellierte Handelskosten | −23,37 | −23,71 |
| Netto | 222,04 | 20,59 |
| M13.44 ohne ETH/BTC-Bedingung | 162,70 | −64,13 |

Die Kursbewegungen erklären rechnerisch rund 186,60 USDT des Unterschieds. Funding war 2026 um 14,50 USDT belastender. Die Handelskosten waren fast gleich. Der Mehrgewinn gegenüber M13.44 lag 2025 bei 59,34 und 2026 bei 84,72 USDT. Die schwächere absolute Performance 2026 ging also mit einer ebenfalls deutlich schwächeren Basis einher. Alle Vergleiche der Zahlungsströme, Ausstiege und Gruppen zerlegen dieselben Buchungen aus verschiedenen Blickwinkeln und dürfen nicht addiert werden.

## 2 · Was während der Positionen geschah

| Mittelwert bzw. Zahl | 2021–24 | 2025 | 2026 |
|---|---:|---:|---:|
| Trades | 443 | 205 | 205 |
| Größter Rückgang ab Einstieg | 9,42 % | 12,71 % | 10,55 % |
| Stunden bis zum ersten Tief | 52,2 | 57,6 | 53,7 |
| Stunden unter Einstieg insgesamt | 52,6 | 67,3 | 59,6 |
| Haltedauer in Stunden | 89,3 | 95,6 | 90,3 |
| Größter Anstieg über Einstieg | 6,22 % | 7,76 % | 7,87 % |
| Maximale Erholung vom laufenden Tief in % des Einstiegs | 10,78 % | 13,95 % | 13,60 % |
| Maximaler Netto-Buchgewinn je Trade in USDT | 3,57 | 4,35 | 3,36 |
| Abgabe vom Höchststand bis Ausstieg in USDT | 3,30 | 3,27 | 3,26 |
| Anfänglicher Stopp | 128 | 48 | 61 |
| Nachgezogener Stopp | 89 | 39 | 27 |
| Halber Rückkauf | 154 | 81 | 64 |

2025 erreichten die Positionen summiert 892,39 USDT an individuellen Nettohöchstständen und gaben bis zum Ausstieg 670,35 ab. 2026 waren es 688,14 und 667,56. Die Höchststände lagen zu verschiedenen Zeiten und sind kein realisierbares Kontoziel. Ein späterer Verlust kann die Rückgabe über den vorherigen Gewinn hinaus erhöhen. Die Berechnung erfasst bereits realisierte Hälften, Funding und Kosten.

Je 117 Positionen endeten nach 120 Stunden. Diese Gruppe erzielte 325,38 gegenüber 221,19 USDT und trägt 104,20 zum Unterschied bei. Weitere 59,52 stammen aus nachgezogenen Stopps, 35,82 aus anfänglichen Stopps und 1,91 aus dem Ersatzkurs bei einem vorzeitigen Serienende. Die zurückgekauften ersten Hälften trugen 220,46 gegenüber 161,99 bei. Zweite Hälften trugen 212,55 gegenüber 147,55 bei. Positionen ohne Teilkauf kosteten 210,97 gegenüber 288,96. [Details zu Ausstiegen](../exit27/exits.md)

**Short-Squeezes bleiben ungeklärt.** Nach einer Stunde lagen Kursanstieg und gesunkenes Open Interest gleichzeitig bei 44/204 gegenüber 46/203 auswertbaren offenen Positionen vor. 2021–24 waren es 110/439. Das Muster ist mit Eindeckungen vereinbar. Direkte Kaufliquidationen des jeweiligen Kontrakts sind nur an Monatsersten beobachtet worden, 2025 bei vier von sieben und 2026 bei einer von fünf untersuchten Buchungen. Die Auswahl ist zu klein für einen Jahresvergleich. [Daten und Grenzen](../squeeze27/coverage.md)

## 3 · Welche Unterschiede bereits vor dem Einstieg erkennbar waren

| Vorlaufend bis spätestens D−1 00 UTC, Mittel je Trade | 2025 | 2026 |
|---|---:|---:|
| Beobachtete Altcoin-Kontrakte | 432 | 529 |
| Geometrischer mittlerer Tagesumsatz der gehandelten Coins | 32,25 Mio. | 14,84 Mio. |
| Zunahme der 24h-Renditedifferenz ETH minus BTC | 2,59 Pp. | 1,45 Pp. |
| Marktbreite, Anteil positiver Coins | 58,89 % | 54,32 % |
| Relative Altcoin-Rendite gegenüber BTC, Rotation als Preisnäherung | +0,67 % | +0,51 % |
| Streuung der 24h-Renditen | 5,90 % | 7,00 % |
| 14-Tage-Volatilität | 8,02 % | 8,34 % |
| Funding über 24h vor dem Stichtag | −10,9 bp | −6,6 bp |
| Veränderung des Open Interest in 24h | +3,86 % | +3,02 % |

Nur die ersten drei Vorabmerkmale trennten die Jahre nach gemeinsamer Holm-Korrektur (je p ≈ 0,0047). Keines trennte zugleich die späteren Gewinner und Verlierer robust in beiden Stichproben. Die ETH/BTC-Veränderung war bei Gewinnern 2025–26 im Mittel 0,49 Prozentpunkte höher, 2021–24 dagegen 0,23 Prozentpunkte niedriger. Sie ist bereits durch die Bedingung Z > 0 vorselektiert. Die Zahl gleichzeitiger Signale lag bei Gewinnern 2025–26 um 3,08 höher, 2021–24 um 1,05 niedriger. Der spätere Befund besteht über die 73 neuen Tests (p = 0,0205), über alle 470 beträgt p = 0,181. Die vollständige Zahl ist erst mit dem archivierten Tages-Open gesichert.

Vorlaufende BTC-/ETH-Liquidationsdaten liegen für nur sechs bzw. vier Buchungen vor. Kein zeitlich passender Osiris-Bestand aus der Vorstudie. Fehlende Daten werden nicht aufgefüllt. Archivierte Messzeitpunkte garantieren keinen Empfang zum damaligen Zeitpunkt.

## 4 · Historische Gegenprobe und Belastung

Zum getrennten Vergleich dienen 443 Buchungen vom 01.12.2021 bis Ende 2024. Die Daten waren bereits in der Forschung bekannt. In diesem Abschnitt endeten 241 Trades positiv und 202 negativ. Bei den Gewinnern erreichte der Rückgang ab Einstieg durchschnittlich 10,99 Prozentpunkte mehr als bei den Verlierern. Für 2025–26 betrug der Abstand 11,27 Punkte. Die Gewinner lagen früher 54,74 Stunden und später 59,21 Stunden länger unter dem Einstieg als die Verlierer und gaben 3,69 bzw. 4,21 USDT weniger ab. Die Pfade hängen selbst von Stopp und Haltedauer ab. Diese Befunde sind nachträgliche Beschreibungen der Gewinnmechanik.

**Die alphabetische Vergabe vergrößert den beobachteten Jahresabstand.** In 10.000 gepaarten zufälligen Platzvergaben je Kostenstufe betrug der mittlere Gewinn bei normalen Kosten 140,12 gegenüber 77,81 USDT. In 78,62 % der Durchläufe lag 2025 vorn. Die mittlere Differenz lag bei 62,31 statt 201,45 USDT. Das mittlere 95-%-Intervall der simulierten Differenzen reicht von −86,49 bis +208,35. Die Reihenfolgen sind keine neuen Marktgeschichten.

| USDT nach Einstiegsjahr | 2025 | 2026 |
|---|---:|---:|
| 1× ohne fünf beste positive Wochen | 103,27 | −72,66 |
| 1× ohne zehn beste positive Trades | 113,52 | −60,92 |
| 1× ohne beide | 65,59 | −103,46 |
| 1× ohne beide, Ø zufällige Vergabe | −16,30 | −80,55 |
| 2× / 3× ohne Entnahmen | 189,10 / 161,83 | 2,40 / −13,18 |
| 2× / 3× ohne beide | 43,17 / 25,45 | −111,37 / −116,59 |
| 2× ohne beide und 15 Minuten später | 1,74 | −75,86 |

Bei Zufallsvergabe und beiden Entnahmen waren 35,5 % bzw. 4,1 % der Kontobeiträge positiv. Die Entnahmen entfernen nachträglich die Vereinigung der Buchungen je Einstiegsjahr, ohne Ersatz oder Änderung des Kontoverlaufs. In 2026 war bereits ohne den besten Coin (0GUSDT) das Netto −2,99 und ohne Februar −13,56. In 2025 blieben ohne MAVUSDT +199,12 und ohne Juni +170,78.

| Getrennte Kontobeiträge in USDT | 2025 | 2026 |
|---|---:|---:|
| Umsatzrang 31–50 | −6,66 | 8,83 |
| 51–100 | 13,21 | 16,52 |
| 101–150 | 86,12 | −44,90 |
| 151–200 | 129,36 | 40,13 |
| BTC-Bulle | 47,85 | 0,35 |
| BTC-Bär | 48,52 | 62,84 |
| BTC seitwärts | 125,67 | −42,61 |

Phasen anhand der BTC-30-Tage-Rendite mit ±10 % Grenzen. Phasen und Ränge sind zwei Aufteilungen desselben Kontos. Die Differenz im Seitwärtsmarkt beträgt 168,27 USDT, davon 103,62 bei 101–150. Diese Aufteilung wurde nachträglich berechnet und begründet keinen Handelsfilter.

## 5 · Statistik und Grenzen

Netto je Trade 2025 minus 2026 +0,983 USDT. Unbereinigtes 95-%-Blockintervall −0,127 bis +2,061 USDT, p = 0,0788. Die Jahresdifferenz ist damit auch ohne Mehrfachkorrektur statistisch unsicher. Das gilt erst recht für das Verhältnis der Gewinne mit einem kleinen Nenner.

Je 100.000 zirkuläre Ziehungen zu vier UTC-Einstiegswochen, einschließlich Leerwochen. Getrennte Ziehungen je Jahr für den Jahresvergleich, gemeinsame Blöcke für Gewinner und Verlierer im jeweiligen Abschnitt. Zweiseitiger zentrierter Test. Weniger als zehn Werte je Seite oder unbrauchbare Ziehungen ergeben p = 1. Holm über 73 Tests und gemeinsam mit den 397 Tests der Vorstudien. Die neuen Tests vergleichen 24 Merkmale je dreimal und zusätzlich das Jahres-Netto je Trade. Alle weiteren Aufteilungen sind deskriptiv. Zeitgleiche Trades können dieselben Marktdaten tragen.

Kursdiagnosen verwenden Minuten-Opens bis zum modellierten Ausstieg einschließlich des Ausführungspreises. Intraminutenextreme fließen in die Stopplogik ein. Die Zeit unter Einstieg zählt alle Minuten unter dem Startpreis, keine zusammenhängende Abverkaufsdauer. Die Erholung ab dem laufenden Tief ist in Prozent des Einstiegspreises gemessen. Die Abgabe ist die Differenz zwischen dem größten Netto-Buchgewinn (Untergrenze null) und dem abgeschlossenen Ergebnis. Das ergibt bei durchgehend negativen Trades den gesamten Verlust. Die Märkte wurden weder nachträglich gefiltert noch anhand der Ergebnisse neu gewichtet.

M18.25 bleibt eine Simulation. Der vorzeitig beendete FTMUSDT-Kontrakt trägt 2025 +1,91 USDT auf Basis eines Ersatzkurses bei. Bei den ursprünglichen Archivgrenzen bleiben Unsicherheiten über Fundinglücken, historische Mindestmengen und eigene Ausführung. 2025 wären ohne die zwei nachträglich rekonstruierten Buchungsbeiträge 225,98, 2026 ohne fünf solche Beiträge 17,23 USDT verblieben. Die Rechnung ersetzt keine erneute Kontosimulation.

## 6 · Prüfdateien

[Alle Kontraste](tests.csv) · [Jahresvergleich und Gegenprobe](summary.csv) · [Gewinner und Verlierer](bywin.csv) · [Ränge und Phasen](matrix.csv) · [Kosten und Verzögerung](stress.csv) · [Zufallsvergabe](random.csv) · [Konzentration](concentration.csv)

Lokale Arbeitsbestände der Vorgänger erforderlich. audited25 entspricht den erzeugten Arbeitsdaten der korrigierten M18.25-Rechnung. In exit27 und squeeze27 die jeweilige Methodik beachten. Aus m1827 mit Python, pandas und NumPy nacheinander study27.py, infer27.py und detail27.py ausführen. Für die zusätzliche Jahresausgabe aus m1827 das Unterverzeichnis random anlegen, random27.py ausführen, dort metadata, series und flags aus audited25 verlinken, years.cpp mit g++ -O3 -march=native -ffp-contract=off -fopenmp kompilieren und mit sieben OpenMP-Threads und Argument 10000 ausführen. Dann aus m1827 stress27.py ausführen. Für den exakten Vergleich aller 48 alphabetischen und 120.000 zufälligen Konten aus m1827/replay bash ../../m1826/verify.sh ausführen. Die Dateien der Wiederholung waren bytegleich, die 336 ursprünglichen Kontotests reproduzierbar.

In maschinenlesbaren Dateien steht period 2024 bzw. year_group 2024 für den gesamten Abschnitt 2021–24, das Feld year jeweils für das einzelne Jahr. c = Kostenfaktor, lag = Verzögerung in Minuten (0, 1, 5, 15), rule = 0 Basis oder 1 Kandidat. Phase 1/2/3 bedeutet Bulle/Bär/seitwärts, band 0–3 die vier aufsteigenden Ranggruppen. random.csv enthält F Kandidat, R Basis, y25/y26 für Netto und b25/b26 nach beiden Entnahmen. Das Studienfenster überlappt mit früheren Untersuchungen.

[Claude-Referenz #2588](https://github.com/Achi1984/meridian/pull/2588) · Sechs Referenztests bestanden. Über PYTHONPATH=../m1827_reference python check27.py wurden für 853 Buchungen sieben Werte pro Minutenpfad und die Holm-Berechnungen über 73 und 470 Tests abgeglichen. Der Abgleich bestätigt Rechenregeln. Historische Daten und tatsächliche Ausführbarkeit wurden von Claude nicht unabhängig verifiziert.
