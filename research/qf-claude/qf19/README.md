# QF19 · Unabhängige Gegenrechnung (#3261)

Reine Rechenprobe an der synthetischen Reihe aus dem Auftrag, keine Marktdaten, keine Handelsidee.
Aufruf: `python3 -I research/qf-claude/qf19/gegenrechnung.py` (Ausgabe: `ausgabe.txt`).
Die Berichte QF04–QF09 liegen im Repo nicht vor. Verglichen wird daher nur gegen die Auftragsangaben.

Reihe: 364 Tage = 52 Wochen, Zyklus [0.01, -0.01, 0, 0, 0, 0, 0], als netto vorgegeben, Kosten 0.0002/Tag.

| Größe | Wert |
|---|---|
| Wochenrendite (jede Woche gleich) | 1.01·0.99−1 = **−0.0001** |
| Gesamtrendite, 52 Wochen | **−0.005187** (Summe der Tagesrenditen exakt 0, Differenz ist Zinseszins) |
| Max. Drawdown (Tagesbasis) | **−1.5036 %**, Spitze nach Tag 1 (1.01), Ende 0.9948 |
| Doppelte Kosten | Zweiter Abzug von 0.0002 täglich: −7.5044 % gesamt, −8.40 % Drawdown. Fehler von −6.99 Prozentpunkten |

## Befunde
1. **Wochenaggregation**: Zusammensetzen der Tage je Woche (nicht Summieren) liefert −0.0001; Summe der Wochen ≠ Gesamt nur durch Zinseszins.
2. **Doppelte Kosten**: Sind die Renditen schon netto, darf nicht erneut abgezogen werden. Bei Tageskosten wächst der Fehler mit 364·0.0002 = 7.28 Punkten. Ob QF04–09 das taten, ist ohne ihre Dateien nicht prüfbar.
3. **Drawdown**: Er hängt an der Reihenfolge innerhalb der Woche (+ vor −) und am frühen Höchststand. Wochenbasis zeigt nur −0.01 % je Woche und unterschätzt ihn stark. Drawdown immer auf Tagesbasis rechnen.
4. **Konstante Wochen**: Alle 52 Wochenwerte sind identisch, Standardabweichung 0. Ein Wochen-Bootstrap liefert ein Konfidenzintervall der Breite 0 (−0.005187 bis −0.005187). Das ist keine Sicherheit, sondern Folge fehlender Streuung. Ein i.i.d.-Tag-Bootstrap derselben Reihe gibt dagegen (−17.8 %, +21.5 %), zerstört die Wochenstruktur und ist ebenso unbrauchbar. Beide Intervalle sind Artefakte der Methode.

## Grenzen der Bootstrap-Aussagen
- Bootstrap erfasst nur Streuung, die in der Stichprobe steckt; bei Null-Varianz sagt er nichts über künftige Unsicherheit.
- 52 Wochen sind wenig; Autokorrelation, Regimewechsel und Kostenschwankung fehlen.
- Block- oder Tag-Resampling ändert Pfad und Drawdown und ist für Drawdown-Aussagen nicht vergleichbar mit der Originalreihe.
- Aus dieser Reihe folgt keine Aussage über Edge oder Marktverhalten.
