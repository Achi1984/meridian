# M20.86–89 · Ergebnisbrücke

[Vorabplan #2940](https://github.com/Achi1984/meridian/issues/2940). Ausgewertet ist das Rotationsteil mit 500 USDT Startkapital aus [#2939](https://github.com/Achi1984/meridian/pull/2939), einschließlich seines eigenen ALGO-Anteils. Das zweite, eigenständige ALGO-Konto bleibt außen vor. Alle Werte beruhen auf simulierten Ausführungen. Die beiden Zeiträume sind Entwicklungsdaten.

## 86 · Abrechnung der Einstiege

In [bridge_stats.csv](bridge_stats.csv) sind die Teilverkäufe eines Einstiegs anhand von Zeitpunkt, Symbol und Strategie zusammengefasst. 181 frühe und 249 späte Einstiege je Kostensatz entsprechen 181 bzw. 255 Verkaufsbuchungen. Der Wert both im Feld leg steht für die gesamte Rotation, algo für deren ALGO-Anteil und long für die übrigen Longs. Bei 14 Basispunkten je Seite ergibt sich folgendes Bild.

| Kennzahl | 29.01.2022–31.12.2023 | 29.01.2024–30.11.2026 |
|---|---:|---:|
| Netto in USDT | −134,06 | +621,59 |
| Trefferquote gesamt | 43,09 % | 57,03 % |
| Trefferquote übrige Longs | 41,50 % | 58,86 % |
| Trefferquote ALGO | 50,00 % | 52,70 % |
| Durchschnitt je Einstieg bei 100 USDT Nominal | −0,244 | +1,002 |
| Netto ohne fünf beste Einstiege | −387,81 | +374,25 |
| Netto ohne fünf beste Verkaufswochen | −286,90 | +250,57 |

## 87 · Zerlegung des Ergebnisunterschieds

Die Identität für das Netto lautet Tageszahl × Eintritte je Tag × (Trefferquote × mittlerer Gewinn + Gegenquote × mittlerer Nichtgewinn). Nullergebnisse gehören zu den Nichtgewinnen. Die [Ergebnisbrücke](bridge_effects.csv) setzt nacheinander frühe durch späte Werte und mittelt die marginalen Beiträge über alle 120 Reihenfolgen nach Shapley. Die fünf Beitragsspalten haben die Einheit USDT.

Von den +755,65 USDT Differenz entfallen rechnerisch +495,56 auf die höhere Trefferquote, +172,55 auf größere Gewinne und +33,06 auf kleinere durchschnittliche Verluste. Die längere Dauer trägt +69,15 bei, die geringere Frequenz −14,67. Rundungsdifferenzen sind möglich. Auf die übrigen Longs entfallen +599,34 USDT des Gesamtunterschieds. Die Zerlegung beschreibt Unterschiede, sie erklärt keine Ursache. Handelsplatz, Marktbedingungen und Positionsgrößen unterscheiden sich.

## 88 · Gleiches Nominal und Extremwerte

per100 skaliert jeden zusammengefassten Nettoertrag mit 100 geteilt durch sein gesamtes Einstiegsnominal. Das ist eine Diagnose gleicher Gewichtung ohne erneute Lotsimulation. Bei dieser Normierung sinkt die durchschnittliche Höhe eines Gewinns von 4,09 auf 3,94 USDT. Der rechnerische Vorteil größerer absoluter Gewinnbeträge entfällt. Für beide Fenster werden jeweils die fünf höchsten positiven Tradeergebnisse oder die fünf besten positiven ISO-Verkaufswochen aus dem Netto entfernt. Teilverkäufe zählen im Wochenvergleich in ihrer jeweiligen Verkaufswoche. Eine Neuberechnung nach den Auslassungen erfolgt nicht.

## 89 · Unsicherheit

[bridge_weeks.csv](bridge_weeks.csv) verwendet 10.000 Wiederholungen mit Startwert 2081. Je Fenster werden ganze ISO-Kalenderwochen einschließlich der Nullwochen mit Zurücklegen gezogen. Angebrochene Randwochen zählen als Wochen. Der Vergleich zieht 101 frühe und 149 späte Wochen getrennt, ausgehend von den realisierten Wochenbeiträgen. Angegeben sind Mittelwerte in USDT pro Woche und die empirischen 2,5-%- und 97,5-%-Quantile der Bootstrap-Mittelwerte bzw. ihrer Differenz.

Bei 14 bp steigt das Wochenmittel um 5,50 USDT. Das 95-%-Intervall der Differenz liegt bei 1,72 bis 9,43 USDT. Nur für ALGO reicht das Intervall von −0,52 bis +2,57 USDT. Abhängigkeiten über Wochengrenzen, Modellauswahl und Handelsplatzwechsel sind damit nicht abgesichert. Das ist kein Prognoseintervall.

Im Modulordner ausführen. FIXED ist die unveränderte fixed.csv aus M20.61–80. Der SHA-256-Abgleich erfolgt vor dem Einlesen. OUT bezeichnet einen vorhandenen Zielordner.

```sh
python bridge.py "$FIXED" "$OUT"
python -m unittest test_bridge
```
