# MA09 · Offline-Referenz Drawdown nach Funding

Eigenständige Prüfrechnung zu #2521, #2525 und #2528. Nur synthetische Daten,
keine Kontoverbindung, kein Netzwerk, keine Handelsregeln. **Sie behauptet
keinen echten M15-Drawdown.**

## Eingabe (JSON, Aufruf `python drawdown_reference.py eingabe.json`)

```json
{"account": "A",
 "equity_rows": [{"account": "A", "ts": "2026-01-01T00:00:00Z", "equity_before_funding": "100"}],
 "funding_events": [{"id": "f1", "account": "A", "ts": "2026-01-01T01:00:00Z", "amount": "-10"}]}
```

- Zeitstempel: ISO 8601, UTC, volle Stunde. Zahlen als Text oder ganze Zahl (Decimal, kein Float).
- Eigenkapital vor Funding je Stunde, lückenlos, mindestens 2 Stunden, immer > 0.
- Funding signiert (+ Gutschrift, − Belastung), ID eindeutig je Konto, Zeitpunkt muss in der Historie liegen.
- Funding zum Zeitpunkt t wirkt inklusive t. Eigenkapital nach Funding = Wert vor Funding + kumuliertes Funding.
- Gleichzeitige Buchungen derselben Stunde werden summiert; die Reihenfolge ist ohne Einfluss.

## Ausgabe

`max_drawdown_pct_before/after` in Prozent, `peak_ts_*`, `trough_ts_*`, `funding_total`,
`equity_after_funding`. Drawdown = (laufendes Hoch − Wert) / laufendes Hoch. Bei gleichem
Hoch gilt der früheste, bei gleichem Rückgang der früheste Tiefpunkt; ohne Rückgang 0 %
mit Hoch = Tief = erster Zeitpunkt.

## Sperre (`status: gesperrt`, Exit-Code 1, kein Ergebnis)

Lücke, doppelte Stundenzeile, doppelte Funding-ID, falsches Konto (Zeile oder Buchung),
fehlende/zu kurze Historie, Funding außerhalb der Historie, Zeit nicht UTC/volle Stunde,
ungültige Zahl, Eigenkapital ≤ 0 vor oder nach Funding.

## Grenzen

Nur Stundenraster; keine Bewertung von Funding-Zeitpunkten zwischen Stunden, keine
Gebühren, Hebel oder Mehrkonten-Aggregation. Test: `python -m unittest discover -s scripts/ma09_reference`.
