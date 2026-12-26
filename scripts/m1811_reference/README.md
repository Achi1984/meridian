# M18.11–20 · Unabhängige Referenz

Reine Rechenreferenz (`reference.py`) ohne Datenzugriff, Orders oder Betrieb.
Test: `python -m unittest discover -s scripts/m1811_reference`

- `classify(n0,n1,n2,n,h)` → `(phase, v, a, long, short, pause)`, v und a exakt als `Fraction`.
- `holm(p)` → 280 angepasste p-Werte; unbrauchbare Tests (None, NaN, außerhalb [0,1]) = 1, bleiben im Nenner.

## Prüfpunkte für die Hauptauswertung (nicht hier umgesetzt)

- **Zeitverfügbarkeit:** nur Daten bis T = D − 1 Tag 00 UTC; Funding höchstens 8 h alt; Korb fest aus #2544, ≥ 90 % verfügbar, gleiche Coins in allen drei Fenstern. Kein Rückdatieren, keine Daten aus 2027.
- **Pausen:** panic/stabilize sperren beide Seiten; eine Pause ist keine Gewinnbuchung, sondern ausgelassener Handel (Differenz zur Basis).
- **Fehlende Messung:** im Konto wie Basis handeln, separat zählen, nie als Gewinn werten.
- **Testdesign:** Kontraste mit leerer Gruppe oder Varianz 0 → p=1. Blockbootstrap (4-Wochen, zirkulär, Leerwochen) ist nicht enthalten. Die 280 Tests sind korreliert; Holm bleibt gültig, aber konservativ.
- **Grenzen:** rückblickend, keine Rohdatenbestätigung. Phasenschwellen (20 %/50 %) sind vorab gesetzt, nicht optimiert. Ein `a`-Wert von genau 0 erlaubt weder Long noch Short.
