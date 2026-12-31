# QF51–54 · Gegenrechnung ALGO-Los (#3321)

Reine Rechenprüfung aus `qf51_input.csv` (39 QF31-Modellabschlüsse, #3315 4654787a), keine Kerzen, keine Signale.
Aufruf: `python3 -I qf51_gegenrechnung.py qf51_input.csv` · Ausgabe: `ergebnis.txt`.

Auslegung (Auftrag ist knapp, Annahmen stehen im Skriptkopf): Nominalbudget 10/0,055 = 181,82 USDT; gleicher Einstieg
ALGO 120/240 = ein Los mit max(ewma), anteilig nach ewma; späterer Einstieg im selben Asset während offener Belegung
[start,end) blockiert; gleichzeitige Assetgruppen teilen den Rest (Budget minus offene Nominale) anteilig ohne Aufstockung;
Netto linear skaliert, Stressnetto = (net − cost) linear skaliert.

Ergebnis: Original joint Netto 116,62 / Stress 86,72, Spitze 2100 Nominal (115,5 USDT Stressverlust).
Vergleich Netto 15,40 / Stress 10,79, Spitze 181,82 (10,00 USDT, Warnschwelle erreicht). Ein ALGO-120-Einstieg blockiert.
Die CSV-Spalte `joint` weicht davon deutlich ab (Netto 61,70); ihre Herleitung ist im Auftrag nicht beschrieben.
