# TS67 · Unabhängige Risikonormierung (#3279)

Reine Nachrechnung mit `decimal` aus dem Auszug #2898 (c28b9ca54ccaf4058395e75e0ddfefefc7154d4d, Prozentpunkte, `auszug-2898.csv`). Keine Markttests, keine Änderung an Bots oder Betrieb.

Kennzahl M = CAGR · 5 / vol. Vergleichsexposition = 5 / vol (Kapitalanteil für 5 Pp Volatilität). Δ = M(RE134) − M(RE81). 8 Paare = Ära × Kosten × Lag.

| Ära | Kosten | Lag | M RE81 | M RE134 | Δ | 5/vol RE81 | 5/vol RE134 |
|---|---|---|---|---|---|---|---|
| early | base | 1 | 5.293 | 7.838 | 2.545 | 0.485 | 0.928 |
| early | base | 2 | 5.313 | 7.821 | 2.508 | 0.485 | 0.926 |
| early | stress | 1 | 5.229 | 7.282 | 2.053 | 0.485 | 0.925 |
| early | stress | 2 | 5.247 | 7.267 | 2.020 | 0.485 | 0.923 |
| late | base | 1 | 4.724 | 5.800 | 1.076 | 0.297 | 0.605 |
| late | base | 2 | 4.745 | 5.837 | 1.091 | 0.297 | 0.601 |
| late | stress | 1 | 4.693 | 5.493 | 0.800 | 0.297 | 0.605 |
| late | stress | 2 | 4.715 | 5.532 | 0.816 | 0.297 | 0.601 |

## Ergebnis
- Δ ist in allen 8 Paaren positiv: +2,0 bis +2,5 (early), +0,8 bis +1,1 (late). Stress-Kosten verkleinern Δ um 0,5 (early) bzw. 0,3 Pp (late); der Lag ändert es kaum.
- RE81 bräuchte nur 0,30–0,49 Exposition, RE134 0,60–0,93. Die Normierung skaliert beide nach unten, sie braucht keinen Hebel.

## Grenzen
- Lineares Skalieren von CAGR und vol ist eine Annahme. Kosten, Slippage, Finanzierung und Liquidität skalieren nicht sicher mit. RE134 zahlt rund 4,4× so hohe Gebühren (81/108 statt 18/24 Orders).
- Drawdown, Calmar und Pfadrisiko gehen nicht in M ein. CAGR über 5 Pp Vol ist keine Sharpe-Quote (kein Risikozins).
- Zwei Ären, ein Datenstand: Die acht Paare sind keine unabhängigen Stichproben. Der Datenstand diente der Entwicklung, ist also kein unabhängiger Nachweis (AGENTS.md, #3231).
- `passes` ist in allen 16 Zeilen False. Diese Auswertung ändert keine Freigabe.
- Nachprüfung der Eingabe gegen #2898 erfolgte nicht, nur der Auszug aus dem Auftrag wurde verwendet.

Tests: `python3 test_risikonormierung.py` (7 Tests).
