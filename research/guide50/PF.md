# PF01–10 · Gemeinsame Budgetprüfung

**PF10 · Keine Freigabe.** Die feste Quote lag im bekannten Testabschnitt vorn. Nur 62 von 422 möglichen Einstiegszeitpunkten kamen zum Zug. Die Reihenfolge bestimmt, welche Strategien Kapital erhalten. Ein neuer Handelsvorteil ist damit nicht belegt.

## PF01–02 · Daten und Zeitgrenzen

Jänner bis November 2025 als Vorlauf, Jänner bis November 2026 als Auswertung, jeweils UTC nach Eintrittszeit. Die Modellkonten beginnen 2026 bei 1.000 USDT. Gesamtbestand ausschließlich aus den folgenden fixierten Quellen.

- [Guide20](../guide20/ledger.txt) mit Trend 4h und Umkehr mit OI. Buchung erst zum Ende der ausgewiesenen Ausstiegskerze.
- [ALGO 120](https://github.com/Achi1984/meridian/blob/5e91fc79d03ded703b20a8a09414698ffdb38898/research/btc11-20/algo.csv) mit BTC-Aufwärtsfilter, 62 Long-Einstiege im Test, kein ALGO-Einzelpfad im Vorlauf. pf_algo.csv übernimmt alle Zeilen mit state gleich 1 und die sechs gleichnamigen Spalten. Einstieg sofort zum Modellkurs, Ausstieg nach 120 Minuten. Bei 7 und 14 bp je Seite stimmen 34,61 und 20,57 bp je Nominal mit der alten Referenz überein.
- [QT341 early](https://github.com/Achi1984/meridian/blob/5520e1812714e9c2b2c2053c7bab1f5923437932/research/qt341-360/legs.csv) mit drei gleich gewichteten Coins um 00:20 und 72 Stunden Haltedauer. pf_legs.csv enthält alle Zeilen mit minute gleich 20. 37 Testkörbe allein ergeben wieder 1.008,88 und 1.006,41 USDT.

## PF03–06 · Auslastung, Kosten und Größe

Ein Korb belegt das ganze Budget bis alle Beine abgerechnet sind. Gleichzeitige Strategien erhalten gleiches Gewicht, ihre Positionen ebenfalls. Erst ein späterer Zeitstempel darf das Budget wieder verwenden. Dieselbe Belegung gilt für den Schattenkalender bei null Kelly-Gewicht. Das vermeidet einen Wechsel des Testkalenders. Ein am Stichtag offener Korb hält seinen Platz und bleibt ohne Ergebnis. Der erste Lauf ließ vier Trendpositionen über die Novembergrenze 2025 aus. Die Korrektur nutzt das Eintrittsdatum und rechnet bis Dezember 2025 ab. Die Gesamtergebnisse blieben gleich. Am Testende war kein Korb offen.

Basis 11, Stress 22 Basispunkte je Seite inklusive Slippage. Funding aus den Quellen. Dreifache Marginrendite je Nominal mit Untergrenze −100 % der jeweiligen Margin bei Abrechnung. Die Untergrenze griff nie. Das Modell prüft keine zwischenzeitlichen Liquidationen für die Guide- und ALGO-Positionen.

57 vorangegangene Körbe und danach nur bereits abgeschlossene Schattenkörbe steuern die Gewichte. [QT341-Kelly](https://github.com/Achi1984/meridian/blob/5520e1812714e9c2b2c2053c7bab1f5923437932/research/qt261-280/wallet.py) maximiert den historischen mittleren Logzuwachs auf Margin, viertelt den Anteil und schrumpft um n/(n+30). Obergrenze 1 % Margin bei 3×. Zweite, separat nach dem ersten Lauf festgelegte Gegenprobe auf Nominalrenditen mit 0,25 × Mittelwert geteilt durch zweites Rohmoment, maximal 3 %. Beide setzen vor 30 Beobachtungen oder bei nichtpositivem Mittelwert aus. Bei 11 bp bleiben 42 und bei 22 bp 45 der 62 Gewichte null. Kein neuer Schwellenwert wurde gesucht.

## PF07–09 · Auslassungen, Konzentration und Rückgang

| Gewichtung | Endstand 11 bp | Endstand 22 bp | Ohne besten Termin 11 bp | Maximaler Rückgang 11 / 22 bp |
|---|---:|---:|---:|---:|
| 3 % fest | 1.033,11 | 1.028,89 | 1.019,10 | 0,85 % / 0,93 % |
| QT341-Kelly | 1.002,98 | 990,28 | 995,60 | 0,85 % / 0,97 % |
| Momenten-Kelly | 1.005,06 | 990,06 | 995,61 | 0,85 % / 0,99 % |

Rückgang nur zwischen abgerechneten Körben. Ohne besten Termin entfällt nachträglich dessen Ergebnis, die übrigen Gewichte bleiben fix. 360 Einstiegszeitpunkte wurden übersprungen. 46 Körbe entfielen auf Trend, zehn auf ALGO, vier auf QT341 und zwei auf Umkehr. Bereits im Guide ausgefilterte oder während einer Einzelposition verworfene Signale fehlen auch hier.

| Auslassung bei 3 % fest | Körbe | 11 bp | 22 bp |
|---|---:|---:|---:|
| Trend | 86 | 1.014,59 | 1.008,83 |
| Umkehr | 61 | 1.032,12 | 1.027,97 |
| ALGO | 52 | 1.031,91 | 1.028,37 |
| QT341 | 59 | 1.028,33 | 1.024,34 |

Jede Auslassung berechnet den Kalender neu. Der Unterschied ist daher keine isolierte Gewinnzurechnung. Die Ergebnisse enthalten bekannte Daten und verwenden teilweise optimistische Modellpreise. Keine Änderung an laufenden Konten.

Im Ordner mit Python 3.12 zuerst `python -m unittest test_pf50`, dann `python pf50.py` ausführen. pf_samples.csv protokolliert je Kostenlauf alle abgeschlossenen Schattenkörbe, die Zahl der vorherigen Beobachtungen und die vorab berechneten Nominalgewichte. Die Ergebnislisten enthalten Endstand, prozentualen Rückgang und Endstand ohne besten Termin.
