# RF16–RF18: unabhängige Quellen- und Validator-Referenz (Claude)
2026-12-29 · Nur lesende Methodenprüfung plus isolierte stdlib-Referenz. Basis: main `bd1cf8d`, RF-Entwurf #3079 Head `7ba3a58` (nur gelesen, nicht verändert). Keine historischen PnL, keine 2027-Daten (Datumsguard 2021–2026), keine Abos/Credentials, keine Bot-/M19.183-/Workflow-Änderung, kein Handel. Synthetische Beispiele sind keine Belege.

## Prüfung der Quellenlage (aus #3079)
Die vier Beispiele (WLD, DYDX, STRK, ARB) sind Kandidaten, keine Receipts: Sie sind Blog- bzw. Live-Dokumentationsseiten ohne unveränderliche Originalversion, ohne Veröffentlichungsuhrzeit, ohne tatsächliche Freigabe und ohne Circulating-Supply-Vintage zum Entscheidungszeitpunkt. Das Urteil INSUFFICIENT_EVIDENCE aus #3079 bleibt richtig; ich habe keine Quelle neu abgerufen.

## Was `rf16_20.py` prüft
- **RF16** `rf16_supply`: Originalversion genau einmal und früheste; nur die jüngste zum Entscheidungszeitpunkt bekannte Revision (kein Rückfüllen); nur-Datum-Veröffentlichung gilt erst ab dem nächsten UTC-Tag; Supply-Nenner muss dieselbe Vintage wie die Revision haben; fällige Freigabe ohne bekannten Ist-Beleg → UNAVAILABLE (geplant ≠ tatsächlich, Basis wird als SCHEDULED/ACTUAL ausgewiesen); Instrument-ID, Listing, Delisting (Delistings bleiben im Universum, solange Entscheidung davor liegt), Migration → ausgeschlossen.
- **RF17** `rf17_daily_funding`: Intervall wird aus Settlement-Zeitstempeln beobachtet und muss dem deklarierten entsprechen; Einheit (fraction/percent/bp) muss einheitlich sein; Tagesäquivalent = Rate · 24/Intervall. Beispiel: 3 bp pro 8 h = 9 bp/Tag, 3 bp pro 4 h = 18 bp/Tag. `rf17_oi_change`: Marktzeit (nicht Ingestionszeit) exakt 24 h auseinander, gleiche Einheit, gleicher Kontraktmultiplikator.
- **RF18** `rf18_paired`: Baseline nimmt jedes Signal, der Screen nur RF15-PASS; gleiche Signal-IDs, gleiche fest eingefrorene Kosten (0,20 % Round-Trip, nur ×1 oder ×2, nicht tunbar). Konten: accepted / rejected / verdict_unknown / outcome_unknown / hindsight (Verdict nicht nachweislich vor Entscheidung). Unbekannte werden nicht geschätzt, sondern als Intervall begrenzt; mit Unbekannten oder <30 Cluster (Asset×Woche) Status INSUFFICIENT_EVIDENCE. `profitability_claim` ist immer `None`.

## Gegenbeispiele (in den Tests)
Fester 8h-Intervallannahme verfehlt 4h-Märkte um Faktor 2; Prozent als Bruch gelesen ergibt 3 %/Tag statt 1 bp/8 h; Ingestionszeit statt Marktzeit täuscht 24 h OI vor; ein später gesetztes Verdict wird nicht als Screen-Vorteil gezählt; ein Screen-Vorteil kann bei verdoppelten Kosten kippen bzw. wachsen und ist daher in beiden Kostenfällen auszuweisen.

## Fehlende Evidenz
Unveränderliche Originalarchive der Tokenomics, historische Ist-Freigaben und Circulating-Supply je Vintage, venuespezifische Listing-/Delisting-Historie, verifizierte Funding-Settlements/Intervallwechsel, OI-Einheiten je Endpoint, ≥30 unabhängige Ereigniscluster über ≥3 Kalenderjahre, authentifizierte RF15-Verdicts mit Zeitstempel vor Entscheidung. Ohne diese bleibt jede Strategieaussage offen.

## Vergleich mit C1/X1/O1 (gescheitert, STATUS.md/#2105)
RF03/RF17 berühren Funding-Carry C1 nur über das Funding-Tagesäquivalent (RF03 ist gerichtet, nicht neutral); RF02-Schwäche überschneidet X1 (relative Stärke); RF03-Crowding nähert O1 (Überhitzung). Die Referenz lässt keine dieser Linien neu laufen; ein Nutzen müsste inkrementell gegenüber identischer Schwäche/Funding/OI-Kontrolle nachgewiesen werden.

## Reproduktion
`python3 -m unittest discover -s research/rf16-20-claude -p 'test_*.py' -v`
