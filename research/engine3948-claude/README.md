# Engine3948 · Kostenzerlegung PF181–190 (#3948)

Unabhängige Offline-Gegenrechnung zu [Guide810](../guide810/README.md). Nur `read` und `groups` aus `study810.py`, Replay, Summen und Zerlegung in `cost3948.py` neu. Keine Änderung außerhalb dieses Ordners, keine Bots, kein Netzwerk.

Verglichen wird das 3×-Netto (Netto minus 2× Kosten je Fill) beider Pfade: Ranking mit 1× Kosten und Ranking mit 3× Kosten (Neuberechnung). Differenz = Größenänderung gemeinsamer Fills + zusätzliche Fills − fehlende Fills. Fills werden über (Start, Coin) gematcht.

Ergebnis: Alle Spalten stimmen mit Guide810 überein (3×: PF182 11,583, 3×Neuberechnung 18,691). Die Differenz von PF182 (+7,108) entsteht fast ganz durch Größenänderung (+6,674), dazu ein zusätzlicher Fill (+0,434). PF184 (−6,990) besteht aus −7,210 Größe, +0,344 zusätzlich, −0,123 fehlend. Basis bleibt unverändert, da das Ranking dort nicht greift. Historische Simulation, kein Vorwärtstest.

```sh
python -m unittest -q
python cost3948.py | diff Ergebnisse.md -
```
