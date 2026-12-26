# RE06–10 · Zwei weitere öffentliche Handelsjournale

## RE06 · Vorauswahl und Herkunft

Vor Abruf der Ergebnisdateien wurden für diese Prüfung zwei V3.2-Varianten und der Stichtag 1. August 2026 festgelegt. Beide CSV-Dateien stammen aus demselben [öffentlichen NinjaTrader-Archiv](https://github.com/HuntersAlgo/huntersalgo-results/blob/623c998f54a917d8e18366382af92e22fb755910/README.md). Sie enthalten hypothetische Backtests. Die gemeinsame Herkunft, der gemeinsame Zeitraum und verwandte US-Aktienindizes begrenzen ihre Unabhängigkeit. Die Vollständigkeit außerhalb der veröffentlichten Auswahl und tatsächliche Ausführungen sind nicht belegt.

- [Hunter3BP · ES 12-26 · 15 Minuten](https://github.com/HuntersAlgo/huntersalgo-results/blob/623c998f54a917d8e18366382af92e22fb755910/v32/hunter3bp/hunter3bp-es-15min-trades.csv). Git-Blob `5a5afb1ff8cf6f1fb3b535e43b3e78c15dc3818b`. SHA-256 `1b532c2f57ed42b2c8deec06462821e5d3e4986c282ae76b341da28f9d7f69fe`.
- [HunterKillShot · NQ 12-26 · 10 Minuten](https://github.com/HuntersAlgo/huntersalgo-results/blob/623c998f54a917d8e18366382af92e22fb755910/v32/hunterkillshot/hunterkillshot-nq-10min-trades.csv). Git-Blob `e055e53f901f83ca66e56877e1f172ea090529d2`. SHA-256 `cd373fcb4b8126615b04748227ddc7e91080d8ea33aa2259e977d5eb0130a567`.

## RE07 · Einzelabrechnungen und Haltezeit

Alle 237 Einzelbeträge und laufenden Summen stimmen mit der vorzeichenrichtigen Preisänderung mal Kontraktzahl und Punktwert überein. Für ES gelten hier 50 USD und für NQ 20 USD je Punkt. Beide Exporte führen sämtliche Gebührenfelder mit null. Alle Trades umfassen einen Kontrakt. Die Zeitstempel folgen der US-Ostküstenzeit laut Herausgeber.

| Journal | Trades | Gewinne / Verluste | Long / Short | Identische Zeitstempel | Median / maximale Haltezeit |
|---|---:|---:|---:|---:|---:|
| Hunter3BP | 23 | 12 / 11 | 13 / 10 | 6 | 75 / 345 Min. |
| HunterKillShot | 214 | 95 / 119 | 100 / 114 | 7 | 115 / 660 Min. |

Identische Ein- und Ausstiegszeiten lassen den Ablauf innerhalb einer Kerze offen. Die Exporte zeigen weder die unterlassenen Einstiege noch den tatsächlichen Kursverlauf zwischen den Zeitstempeln.

## RE08 · Kalendervergleich und Häufigkeiten

| Journal | Mai–Juli 2026 brutto | August–Oktober 2026 brutto | Spätere Treffer bei bekanntem Vorzeichen |
|---|---:|---:|---:|
| Hunter3BP | 4.150 USD aus 13 Trades | 1.975 USD aus 10 Trades | 0 von 10 |
| HunterKillShot | −12.780 USD aus 94 Trades | 47.310 USD aus 120 Trades | 0 von 120 |

Die frühe Periode liefert getrennt den häufigsten Gewinn, Verlust und die häufigste Kontraktzahl. Bei Gleichstand wird der zuerst beobachtete Wert gewählt. Die spätere Prüfung kennt das Vorzeichen bereits. Die Treffer messen lediglich die Wiederholung der Beträge und der Größe. Die Positionsgröße allein stimmt bei allen 130 späteren Abschlüssen überein.

Bei Hunter3BP kam jeder frühe Gewinn und jeder frühe Verlust nur einmal vor. Die ausgewählten +300 und −400 USD sind damit beliebig. Lässt man alle gleich häufigen Beträge zu, ergibt sich ein späterer Treffer. Bei HunterKillShot trat +2.415 USD zweimal auf. Drei Verlustbeträge kamen jeweils zweimal vor. Auch unter Zulassung aller Gleichstände gab es später keinen Treffer. Das spricht gegen eine verlässliche Rekonstruktion aus konstanten Auszahlungsbeträgen. Die Einstiegsregeln bleiben unbekannt.

## RE09–10 · Kosten und Gewinnkonzentration

Alle Beträge in USD. Die Kostenannahmen gelten pro Kontrakt für Kauf und Verkauf zusammen. Sie sind Sensitivitäten ohne Nachweis der realen Gebühr oder Slippage. Die fünf besten aktiven ISO-Wochen nach Ausstiegszeit werden für jede Kostenstufe separat ermittelt und deren Summen abgezogen. Folgetrades bleiben unverändert.

| Journal | Kosten | Ergebnis | Ohne fünf beste Wochen | Max. Rückgang geschlossener Trades |
|---|---:|---:|---:|---:|
| Hunter3BP | 0 | 6.125 | −1.350 | 1.762,50 |
| Hunter3BP | 10 | 5.895 | −1.500 | 1.782,50 |
| Hunter3BP | 20 | 5.665 | −1.650 | 1.802,50 |
| HunterKillShot | 0 | 34.530 | −4.760 | 28.940 |
| HunterKillShot | 10 | 32.390 | −6.550 | 29.560 |
| HunterKillShot | 20 | 30.250 | −8.340 | 30.180 |

Die Korrektur betrifft fünf von 18 bzw. 26 aktiven Wochen. Beide Ergebnisse kippen bereits vor Kosten. Die Beträge lassen ohne Kapital- und Marginangaben keinen direkten Vergleich von Rendite oder Risiko zu.

### Reproduktion

Beide verlinkten Rohdateien unverändert mit ihren Originalnamen im selben Ordner speichern. Die Prüfung verwendet ausschließlich die Daten und führt keinen fremden Code aus. Die Integritätsprüfung umfasst SHA-256, Reihenfolge, Zeitgrenze Wien, Gebührenfelder sowie die Summen pro Trade und im ganzen Export.

    python external195.py /path/to/csv-folder
    python -m unittest test_external195

[Alle Perioden und Kostenstufen](external195.csv)
