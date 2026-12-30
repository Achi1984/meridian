# BTC · Auswertung am 30.12.2026

**Grid und Scalp waren bereits deaktiviert. Bei BTC Entry erfüllen Original und Quartil das Stoppkriterium für ein negatives Jahr nach Kosten.** Für Directional fehlt ein eigener Jahrestest. Die gemeinsame stündliche Kurs- und Funding-Erfassung versorgt auch Directional und die Dashboard-Prüfung.

Alle Beträge in USDT bei 1.000 Startkapital je Konto. [Kernarchive mit Regeln und Belegen](https://github.com/Achi1984/meridian/tree/paper-archive/archive/paper-bots) auf Basis von `paper-dashboard-data@bb7e6796`.

## Spot Grid · 28.11. bis 15.12.

| Variante | Ausführungen | Kauf-Verkauf-Zyklen | Gebühren | Ergebnis inkl. Bestand | BTC-Restwert |
|---|---:|---:|---:|---:|---:|
| Fix | 401 | 198 | 9,84 | −110,02 | 197,53 |
| Adaptiv | 142 | 53 | 2,80 | −96,46 | 208,72 |
| Modellfilter | 1 | 0 | 0,01 | −121,96 | 367,33 |

Im fallenden Markt verlor passives Halten mit je 50 % BTC und USDT 121,90. Das adaptive Raster lag 25,44 darüber. Der Modellfilter pausierte 1.190-mal und beließ das anfängliche Kursrisiko weitgehend im Konto. Ab 03.12. waren nur Verkäufe möglich. **Alle drei Restbestände waren bei Stopp offen**, bewertet zu 44.990,90 je BTC.

Das Modell verlangt, dass die 15-Minuten-Kerze das Limit um mehr als 0,03 % durchläuft, und berechnet 0,10 % je Ausführung. Im [Nachtrag](https://github.com/Achi1984/meridian/tree/615e1d61afd971e4573cc1e6fa261aa18b30ecf9/archive/paper-bots/btc-grid-paper/supplements/replay) reproduzieren 1.637 Kerzen je Konto und 672 Kerzen Vorlauf die drei Endstände und alle 544 modellierten Ausführungen. Die Reihenfolge echter Kurse innerhalb einer Kerze ist damit nicht belegt.

## Scalp · 29.11. bis 03.12.

**192 Abschlüsse, −51,98 vor Funding, Profitfaktor 0,123, nichts offen.** Long verlor 23,21 bei 79 Abschlüssen, Short 28,78 bei 113. Eine Zuordnung zu Marktphasen fehlt.

- **Einstieg.** Ausbruch aus der 20-Minuten-Spanne bei mindestens doppeltem Medianvolumen, modelliert zur nächsten Eröffnung. 123 Signale wurden mehr als zwei Minuten später erfasst, eines zeitnah. Für 68 fehlt die Einstufung. Tatsächliche Ausführbarkeit ist damit kaum belegt.
- **Kosten.** Bei 100 Nominalwert je Trade fallen je Seite 0,08 % Gebühren und 0,05 % Slippage an. Gebühren allein summieren sich auf 30,72. Auch nach deren Rückrechnung bleiben −21,26 inklusive Preiseffekt.
- **Ausstieg.** 55 Stopps bei 0,35 % Abstand ergaben −30,81. 130 Ausstiege nach zehn Minuten kosteten 25,31. Nur sieben Trades erreichten das Ziel von 0,80 % und gewannen zusammen 4,13. Das Kernarchiv rekonstruiert alle Abschlüsse aus 218 Berichtsständen. Durchgehende Geld- und Briefkurse fehlen.

## BTC Entry · unabhängig nachgerechnet

Die Regel prüft den 7- gegen den 30-Tage-Trend, zwei aufeinanderfolgende 12-Stunden-Spannen und einen bestätigten Stundenrücksetzer. Einstieg zur nächsten Stundeneröffnung. Das Quartil verlangt zusätzlich einen Schluss im äußeren Viertel der Bestätigungskerze in Trendrichtung. Der anfängliche Stopp liegt am Extrem der beiden Signalkerzen. Er wird mit dem dreifachen 22-Stunden-ATR nachgezogen. Bei Kurslücke über den Stopp oder Trendwechsel gilt der Eröffnungskurs.

| Zeitraum | Original · Abschlüsse / netto | Quartil · Abschlüsse / netto | Doppelte Kosten · Original / Quartil |
|---|---:|---:|---:|
| 2025 | 110 / −81,65 | 75 / −26,93 | −158,23 / −79,63 |
| Jan.–Okt. 2026 | 116 / −20,49 | 76 / +17,84 | −100,58 / −37,08 |

Je Seite 0,05 % Gebühr und 0,03 % Slippage, dazu Funding. 2025 entfielen durch das Quartil 38 Trades mit −63,23. Drei dadurch mögliche zusätzliche Einstiege kosteten 8,51. Im Quartilkonto verloren 31 Long-Trades 36,11, während 44 Shorts 9,17 gewannen. Von 75 Ausstiegen waren 70 reguläre Stopps und fünf Kurslücken. Das positive Teilergebnis 2026 fällt ohne die zwei besten Abschlüsse auf −58,24.

**Vorwärtsvergleich vom 10. bis 30.12., 22 Uhr UTC.** 426 von 486 Stunden waren bärisch, 59 neutral, eine bullisch. Alle sechs Originalabschlüsse waren Shorts (+1,44). Das Quartil vermied zwei Verluststopps und erzielte +7,27 aus vier Abschlüssen. Directional wiederholt bislang die sechs Originalabschlüsse. Sie zählen nur einmal. Keine Position offen.

**Nachweis.** [Eingabe-ZIP, Ergebnis und SHA-256](https://github.com/Achi1984/meridian/tree/paper-archive/archive/paper-bots/btc-entry-quartile-forward/core/annual) aus Artefakt `16417230863`. Die unveränderte `btc_entry_quartile.py` aus `a4bbe38d2c28` verarbeitete 16.776 Stundenkerzen und 2.007 Funding-Einträge. Die erneute Berechnung bestätigt die veröffentlichte Studie auf denselben Daten. SHA-256 des Ergebnisses `72f992e5b7bf503686f5cc45c9636af35e371f428b5237d66ad5737711296ef0`.
