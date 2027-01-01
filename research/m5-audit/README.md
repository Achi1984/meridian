# M5 · Unabhängige Gegenrechnung ALGO 120/240 und WLD (#3236)

**Ergebnis.** Alle Kennzahlen der [Inventur](../paper-inventory-2026-12-30/README.md) für `algo-120/V12.61`, `algo-240/V12.67` und `wld-breakout-forward/baseline` (Abschlüsse, Netto, Profitfaktor, Netto ohne die drei größten Gewinner) stimmen mit meiner Neuberechnung aus den Einzelabschlüssen überein. Als **unabhängiger Nachweis** taugt keine der drei Reihen. Stand 31.12.2026. Nur Paper, nichts an Konten, Workflows oder bestehenden Studien geändert.

## Quellen und Rechenweg

- ALGO: Branches `v12-algo-120` (f6dd3f9) und `v12-algo-240` (c0d064a) laut [refs.txt](../paper-inventory-2026-12-30/refs.txt). Je `state.json` plus `events/*.json`; nur Ausstiege zählen. Blob-IDs stehen in [data/](data/).
- WLD: `paper-dashboard-data` bb7e679, `wld-breakout-forward.json` (SHA-256 `77e7c54d…`, identisch zu [input-sha256.txt](../paper-inventory-2026-12-30/input-sha256.txt)) und `wld-gate-60d.json`.
- [extract.py](extract.py) zieht daraus kompakte Fixtures (`data/`), [audit.py](audit.py) rechnet ohne den Inventur-Generator neu und schreibt [results.json](results.json). Abgeglichen wird gegen die unveränderte `variants.csv`.
- Je Abschluss geprüft: Brutto = (Ausstieg − Einstieg) × Menge; Netto = Brutto − Gebühren − Funding (WLD zusätzlich − Slippage). Größter Abweichungsbetrag 0,0. Kontostand (`state.json` bzw. Kontosummen) stimmt mit der Summe der Abschlüsse überein, keine offene Position.
- Top-3-Konzentration = Summe der drei größten Gewinner ÷ Summe aller Gewinne. Maximaler Rückgang aus der Reihe der abgeschlossenen Abschlüsse. Vorzeichen-Umkehr-Test (exakt bis 16 Abschlüsse, sonst Monte Carlo mit Seed 1) als grobe Orientierung, kein Nachweis.

## Kennzahlen

| | ALGO 120 | ALGO 240 | WLD Baseline |
|---|---|---|---|
| Abschlüsse / Zeitraum | 9 / 9,6 Tage | 8 / 9,5 Tage | 22 / 19,2 Tage |
| Netto USDT | 68,42 | 41,70 | 6,50 |
| Profitfaktor | 5,59 | 2,15 | 1,21 |
| Top-3-Anteil an Bruttogewinnen | 71,7 % | 83,4 % | 46,4 % |
| Netto ohne Top 3 | +8,70 | **−23,38** | **−10,88** |
| Gebühren (Anteil am Brutto) | 12,66 (15,6 %) | 11,24 (21,2 %) | 3,53 + Slippage 2,20 (46,9 % zus.) |
| Funding gesamt | 0,005 | 0,008 | −0,010 |
| Max. Rückgang, nur Abschlüsse | 14,89 (1,45 %) | 36,36 (3,44 %) | 11,63 (1,14 %) |
| Vorzeichen-Test p | 0,09 | 0,38 | 0,71 |

## Befunde

- **Gebühren.** ALGO: 7 bp je Seite exakt in allen Abschlüssen, kein getrennter Slippage-Ansatz. Doppelte Gebühren senken ALGO 120 auf 55,76 und ALGO 240 auf 30,46. Letzteres deckt sich mit dem `stress`-Wert im Journal. WLD trägt 8 bp plus 5 bp Impact, zusammen 5,73 von 12,22 Brutto.
- **Funding.** Nur zwei von neun bzw. acht ALGO-Abschlüssen kreuzen einen 8-Stunden-Abrechnungszeitpunkt (0/8/16 UTC, Annahme), und genau diese haben Funding ungleich null. WLD: 10 von 22, ebenfalls deckungsgleich. Funding ist bei diesen Haltedauern vernachlässigbar (höchstens 0,2 % des Nettos). Bei WLD nutzt das Modell den 1-Minuten-Eröffnungs-Mark als Näherung.
- **Datenlücken.** ALGO: Journal ohne erkennbare Lücke, Einstiege und Ausstiege gehen auf, keine offene Position. Die Ausstiegszeit wird aber nicht gegen Marktdaten geprüft. WLD: 920 von 920 erwarteten 30-Minuten-Kerzen, davon 26 (2,8 %) nachgeholt, zwei Abschlüsse betroffen. Die Einstiegsmeldung trifft im Median 43 Minuten (max. 66) nach dem Einstiegszeitstempel ein, gefüllt wird modellhaft zum nächsten Eröffnungskurs, nicht zu echten Quotes. Abweichend von der Inventur liegt der Rückgang bei ALGO höher (2,85 % bzw. 4,90 %), weil dort der beobachtete Verlauf inklusive offener Zeit zählt. Ich weise nur den Wert aus Abschlüssen aus.
- **Konzentration.** ALGO 240 und WLD sind ohne ihre drei größten Gewinner negativ. WLD verdankt sein gesamtes Netto (6,50) den Top 3 (17,38). ALGO 120 bleibt knapp positiv.

## Eignung als unabhängiger Nachweis: nein

1. **Keine zwei Messungen.** ALGO 120 und 240 teilen 8 von 9 Einstiegszeitpunkten (nur 22.12. 23:30 fehlt bei 240) und unterscheiden sich allein in der Haltedauer. Lab150 `reversal/ALGO/2` meldet exakt dieselben acht Ergebnisse wie ALGO 240. Das sind eine Signalreihe und kein Bestätigungsfall.
2. **Zu kleine Stichproben.** 8 bis 22 Abschlüsse in 10 bis 19 Tagen, unter der Schwelle von 30 Abschlüssen der Inventur. Kein Test erreicht p < 0,05.
3. **Widerspruch zum Jahrestest.** ALGO 240 ist vorwärts positiv, der zugeordnete 365-Tage-Test (V12.151, Binance statt OKX) liegt bei −310,31 USDT. Für ALGO 120 gibt es nur eine abweichende Familie (V12.156, 1,5 %, −455,51). Das bleibt ein Grenzfall für den Owner.
4. **Entwicklungsdaten.** Laut Owner-Entscheidung vom 30.12.2026 (#3231) sind für Entwicklung genutzte Daten kein unabhängiger Nachweis. Ob die Regeln V12.61/V12.67 vor dem Start am 21.12. festlagen, belegen die Quellen nicht. WLD startete nach dem 60-Tage-Gate (bis 11.12.), das Forward-Netto je Trade (0,30) liegt unter dem Gate (0,38), ohne Top 3 aber im Minus (Gate +5,58). Spätere Anpassungen sind nicht ausgeschlossen.
5. **Kostenmodell.** ALGO-Gebühren sind pauschal, keine Quote und kein Fill. Alle Reihen sind Modellrechnungen, keine Orders.

## Grenzen

Ich habe keine Marktdaten neu geladen und keine Regeln nachgebaut; geprüft ist die Arithmetik und innere Konsistenz der Journale, nicht die Signalerzeugung. Der 8-Stunden-Takt ist eine Annahme, die die Daten stützen. Die Inventur wurde nicht verändert. Maßnahmen (Stopp, Behalten) leite ich nicht ab.

## Test

```sh
python3 -B -m unittest discover -s research/m5-audit -v
```

Neu extrahieren (optional, braucht die fixierten Commits: `git fetch --no-tags --depth=1 origin <sha>`): `python3 -I research/m5-audit/extract.py && python3 -I research/m5-audit/audit.py`.
