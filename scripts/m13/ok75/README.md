# Meridian M13.71–75 · Rückkäufe nach Handelsumsatz

24.12.2026 · [Vorabplan #2387](https://github.com/Achi1984/meridian/issues/2387) · [Claude-Referenz #2388](https://github.com/Achi1984/meridian/issues/2388) · [Kontrolle #2386](https://github.com/Achi1984/meridian/pull/2386)

**Keine Freigabe.** Die umsatzabhängige Staffelung reduziert auf beiden Börsen die Zahl großer Einzelkäufe. Der Mehrertrag ist zu klein und wechselt das Vorzeichen. Weitere Squeeze-Halbierungen kosten auf beiden Märkten Ertrag. Die sinnvollste Anschlussprüfung gilt Mindestmengen, Rundung, Latenz und den tatsächlichen Kaufpreisen bei unzureichender Tiefe.

## M13.71 und M13.73 · Rückkauf vor dem Zeitlimit

Jeweils die Einstiege und Mengen der Kombination aus Umsatzlimit und Wochenrisiko aus M13.70. 41 OKX- und 131 Binance-Trades im Standardlauf. 1.000 USDT ursprüngliches Modellkapital, feste Nominale pro Kostenlauf, kein erneutes Investieren der Ertragsdifferenz. 01.12.2021 bis 30.11.2026 UTC, bekannte Daten. 2027 bleibt gesperrt. Kein Zugriff auf laufende Konten.

Die Referenz behält die bisherige Funding-Halbierung und den sofortigen Restkauf am Stopp oder nach 120 Stunden. Die gleiche Staffel kauft ab Minute 7196 jeweils den Rest geteilt durch die Zahl verbleibender Ausführungen. Die Umsatzregel kauft in Minute 7195 bis 7199 höchstens 1 % des abgeschlossenen Vor-Minuten-Umsatzes, bei fehlendem Umsatz nichts. Alle Regeln kaufen den Rest spätestens in Minute 7200 oder sofort beim Stopp. Der Stopp hat Vorrang. Funding wird vor dem gleichzeitigen Rückkauf auf die offene Menge gebucht. Claudes unabhängig implementierte Referenz prüft Zeitpunkte und Mengen jedes Rückkaufs.

| Modell | OKX Ergebnis | OKX Stress | Binance Ergebnis | Binance Stress |
|---|---:|---:|---:|---:|
| Sofort | 129,41 | 20,66 | 141,10 | 16,42 |
| Fünf gleiche Käufe | 129,10 | 20,62 | 141,01 | 16,39 |
| Umsatzabhängig | 129,91 | 21,63 | 141,05 | 16,50 |
| Frühe Squeeze-Halbierung | 105,05 | 29,58 | 108,38 | 16,06 |
| Squeeze und Umsatz | 105,40 | 30,12 | 108,49 | 16,11 |

[Gesamtergebnisse](results.csv) in USDT. Standard 10 Basispunkte je Seite. Stress 20 Basispunkte je Seite abzüglich der fünf höchsten positiven Summen nach UTC-Einstiegswoche im teureren Lauf. Gebühren auf den jeweiligen Rückkaufwert. OKX-Funding weiter mit Ersatzpreisen gemäß #2383. Exakte Kontoabrechnungen, Margineffekte und neue Einstiegsmöglichkeiten nach früherem Schließen sind nicht enthalten.

## M13.72 · Wie groß sind die Käufe?

| Markt und Modell | Käufe gesamt | Über 1 % des Vorminutenumsatzes | Höchster Anteil | Unter 5 USDT |
|---|---:|---:|---:|---:|
| OKX sofort | 49 | 4 | 7,80 % | 0 |
| OKX gleiche Käufe | 137 | 5 | 43,28 % | 50 |
| OKX umsatzabhängig | 57 | 1 | 3,53 % | 5 |
| Binance sofort | 147 | 13 | 105,93 % | 7 |
| Binance gleiche Käufe | 415 | 21 | 21,19 % | 174 |
| Binance umsatzabhängig | 176 | 0 | 1,00 % | 22 |

Der verbleibende große OKX-Kauf ist der abschließende MUBARAK-Rest von 13,07 USDT bei 370,41 USDT Vorminutenumsatz. Fünf USDT sind hier ein Prüfwert. Tatsächliche Mindestgrößen und Rundungsregeln pro Kontrakt sind offen. Die Anzahl zusätzlicher Kleinstkäufe ist ein praktisches Risiko.

**OKX.** Aus den [öffentlichen L2-Archiven](https://www.okx.com/historical-data) wurden Snapshots und Updates strikt vor dem Kauf rekonstruiert. 179 von 182 Zeitpunkten mit gültigen Daten, Alter im Median 19 ms, höchstens 601 ms. Drei Zeitpunkte bei AVAAI und POPCAT entfallen wegen ungültiger Buchdaten. Kontraktfaktor aus dem Verhältnis von Basisvolumen zu Kontrakten der Vorminute, mit Prüfung gegen Handelsspanne und Archivhash. Im Standardlauf passen 43 von 49 sofortigen und 52 von 57 umsatzabhängigen Käufen in die sichtbare Menge am besten Briefkurs. Das sind hypothetische Ausführungen ohne garantierte Verfügbarkeit.

Für den [paarweisen Vergleich](ask_delta.csv) müssen auf beiden Seiten sämtliche Käufe vollständig in die beste Briefmenge passen. Das Szenario ersetzt den modellierten Ausstiegspreis durch den vorherigen Briefkurs, belässt den Stopp mindestens beim ursprünglichen Stoppfüllpreis und berechnet 5 Basispunkte Gebühr statt 10 Basispunkten Gesamtkosten beim Rückkauf. Die Einstiegskosten bleiben gleich. Unter diesen Annahmen ergeben sich für 33 gemeinsame Trades 95,75 USDT sofort und 96,00 USDT umsatzabhängig. Dieser nachträgliche Vergleich schließt schwierige Ausführungen aus. Über alle fünf Varianten gleichzeitig passen nur [28 Trades](paired_ask.csv).

**Binance.** Die [USD-M-Archive](https://data.binance.vision/?prefix=data/futures/um/daily/bookDepth/) liefern aggregierte Tiefe im positiven 1-%-Band für 511 von 552 Zeitpunkten. Nur strikt frühere Werte mit höchstens 300 Sekunden Alter sind zulässig. Median 29 Sekunden. Kein beobachteter Rückkauf überstieg das gesamte Band. Daraus folgt kein genauer Ausführungspreis. Die [Aufstellung](depth.csv) trennt fehlende Beobachtungen von kleinen Orders.

## M13.74 und M13.75 · Squeeze und Robustheit

Zusätzlicher Schutz gemäß M13.65 bei einem Anstieg um mindestens 5 % in 60 Minuten und mindestens verdoppeltem 15-Minuten-Umsatz. Nur das erste Signal aus Funding und Squeeze halbiert. Bei unveränderter Schlussregel kostet das auf OKX 24,36 und auf Binance 32,72 USDT. Das bessere OKX-Stressergebnis lässt sich auf Binance nicht bestätigen.

Die Umsatzregel allein verbessert 13 von 22 veränderten OKX-Trades und 36 von 67 Binance-Trades. Nach Abzug der fünf besten Wochen der Differenz sind es −0,55 und −0,98 USDT. Diese Diagnose misst den Zusatznutzen gegenüber sofortiger Schließung. Die Stresstabelle betrachtet dagegen die gesamten Gewinne jeder Variante.

[112 bisherige plus acht neue Tests](family.csv). Vierwochen-Blockbootstrap mit 20.000 Ziehungen auf Wochenwerten der Varianten. Höchster t-Wert 2,52. Alle acht korrigierten Holm-Werte liegen bei 1,00. Der Test betrifft die Gesamtergebnisse, keinen unabhängigen Nachweis für eine bessere Ausführung. Keine Optimierung oder automatische Freigabe.

## Wiederholung

Im Verzeichnis scripts/m13/ok75 mit Python 3.11+, NumPy und pandas sowie den historischen Eingaben aus [M13.70](../ok70/README.md). Die vier OKX-q-Dateien und die Binance-Minutenpfade werden weiterhin benötigt. Die reduzierten Buchdaten liegen im Ordner.

```sh
python replay75.py
python analysis75.py
python -m unittest discover
python -m unittest discover -s independent75
git diff --exit-code -- '*.csv'
```

Der erste Aufruf erzeugt trade.tmp, leg.tmp und jobs.csv. Die beiden temporären Dateien bleiben lokal. Für eine Neuerhebung dienen book75.py (Partitionen 0–3) und bands75.py, asks75.py (0–7), retry75.py (0–3, zweites Argument 4) sowie scale75.py. Historische GitHub-Läufe [Binance](https://github.com/Achi1984/meridian/actions/runs/51557171074), [OKX](https://github.com/Achi1984/meridian/actions/runs/51557292030), [alternativer Archivpfad](https://github.com/Achi1984/meridian/actions/runs/51557685576) und [Kontraktfaktor](https://github.com/Achi1984/meridian/actions/runs/51557374334). Die Zeilentrenner des alternativen Abrufs wurden normalisiert. Kein Workflow ist Teil dieses Forschungszweigs.
