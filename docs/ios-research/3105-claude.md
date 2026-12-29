# #3105 · Achi 2027 · Strategie-Vergleich kritisch prüfen

Ausschließlich Recherche, Entwurf. Keine Datenläufe, keine Live-Abfragen, keine Holdout-Daten, keine Kosten, keine Änderung an Bots, M19.183, Workflows oder Deployments.

## 1. Stand und Grenzen der Quellen

- **iOS-Referenz nicht lesbar.** `ios/MeridianAchi` und Commit `a0ca3470b801e49444b1294bbc00b53882cc11ba` (#3104) existieren in diesem Checkout nicht (`ios/` fehlt, `git cat-file` meldet kein Objekt; der Checkout hat nur `5906c92`). Die Rangliste der App wurde deshalb **nicht gelesen**. Die drei Fehlschlüsse unten sind **typische Fehlerbilder von Strategie-Ranglisten**, belegt aus dem Repo. Ob die iOS-Rangliste sie enthält, ist **ungeprüft** und im Commit nachzuprüfen.
- **JB19 / RF-Berichte:** Unter diesen Namen liegt im Repo keine Datei (Suche über `research/`, `docs/`). `research/rolling-2027/README.md` nennt „RF/RE/GB/WS/JB-Varianten" nur als künftige, noch nicht gestartete Kandidaten. Als Ersatz dienen die tatsächlich vorhandenen Berichte (Pfade unten). **M19.183** ist laut Vertrag eingefroren und wurde nicht angefasst. Eine Datei dazu gibt es hier nicht.
- Alle Zahlen im Gegenbeispiel (Abschnitt 3) sind **synthetisch** und belegen nichts über echte Strategien.

## 2. Die drei größten Fehlschlüsse

### F1 · Ein Rang aus Backtest-/Paper-Zahlen gilt als Beleg für Edge
Rangliste nach Netto-PnL oder Rendite vermischt Entdeckungs-, Holdout- und Paper-Stände.
- Belege: `research/rolling-2027/README.md` (Punkt 5: freigegebene Daten sind „fortan beobachtet, niemals erneut unabhängiger Test"; Punkt 4: Ergebnis ohne Receipt = `OBSERVED_ONLY`). `research/PAPER-BOT-EDGE-RETIREMENT-2026-10-04.md`: kein Legacy-Paperledger mit robuster positiver Nettokante. `research/BTC-FOCUS-STRATEGY-REPEATABILITY-2026-12-03.md`: „kleine, kurze … Stichproben, keine nachgewiesene wiederholbare Nettokante".
- Folge: Rang 1 mit 1 Trade (`research/INDEPENDENT-PAPER-BOT-AUDIT-2026-12-01.md`: Daytrader „1 closed trade") schlägt Rang 2 mit 100 Trades, obwohl er statistisch nichts aussagt.

### F2 · Unvergleichbare Ledger, Kosten und Basislinien werden in einer Spalte verglichen
Modellierte Paper-Fills, OKX-Demo-Fills und Candle-Replays stehen nebeneinander; „Cash unverändert" gilt als Benchmark.
- Belege: `research/BTC-FOCUS-STRATEGY-REPEATABILITY-2026-12-03.md` (Daytrader/Fib teils modellierte Fills, nur Fib mit Demo-Fills, Compounder = Replay, Funding unverifiziert); `research/INDEPENDENT-PAPER-BOT-AUDIT-2026-12-01.md` („Cash comparison means unchanged starting cash, not a risk-matched market benchmark", „Not reported is not zero", Ledger „separate", Währungen USD/USDC); `docs/strategy-lab/HISTORICAL_TRIAL_LEDGER_20261015.md` (Inventar „bounded and incomplete", Unbekanntes ist „UNKNOWN, not zero").
- Folge: Fehlende Kosten/Drawdown werden als 0 gelesen, die Rangliste belohnt fehlende Daten.

### F3 · Mehrfachtests und gleichzeitige Kandidaten gelten als unabhängige Evidenz; Pass = Freigabe
Viele Varianten im selben Zeitraum, nur die besten sichtbar; ein „PASS" wird als Handelsreife gelesen.
- Belege: `research/rolling-2027/README.md` Punkt 2 („Gleichzeitige Strategien desselben Zeitraums gehören zu derselben statistischen Kohorte", „keine unterdrückten Fehlversuche"). `research/PERSISTENT-CROSS-VENUE-FUNDING-SPREAD-V4-STAGE-A-RESULT.md`: PASS bei **9 Round-Trips**, ohne Verlust, Profit Factor „undefined/∞", Entscheidung nur `V4_PASS_PROSPECTIVE_PAPER_ONLY`. `research/LOW-VOLATILITY-RANK-WEIGHTED-V2-HOLDOUT-EVIDENCE.md`: „HOLDOUT PASS / PROSPECTIVE PAPER REVIEW ONLY / LIVE BLOCKED". `STATUS.md`: erfolglose Linien (Funding-Carry C1, X1, O1, P1 …) „nicht erneut testen".
- Folge: Ein PASS ist eine Stufe in einem Gate, keine Rangposition; ohne Anzahl der gesichteten Varianten ist die Rangliste selektionsverzerrt.

## 3. Gegenbeispiel (synthetisch)

Drei erfundene Strategien, je 12 Monate, gleiche 10 000 USD, Zahlen vor Kosten/nach Kosten unterschiedlich erfasst:

| | A | B | C |
|---|---|---|---|
| Trades | 3 | 120 | 40 |
| Netto-PnL laut Liste | +6,0 % | +4,0 % | +1,0 % |
| Kosten eingerechnet | nein (Modellfill) | ja (Demo-Fills) | ja |
| Funding | nicht erfasst | erfasst | erfasst |
| Max. Drawdown | „nicht berichtet" | 3,5 % | 1,0 % |
| Gesichtete Varianten | 20 (nur A gezeigt) | 1 | 1 |

Rangliste nach Netto-PnL: A, B, C. Korrektur: A mit 8 bp je Seite (6 Fills ≈ 0,5 %) und unbekanntem Funding ist **nicht bewertbar** (INSUFFICIENT_EVIDENCE). Bei 20 Varianten ist ein bestes Ergebnis von +6 % bei 3 Trades auch bei Nullkante erwartbar. B und C sind vergleichbar: Rendite/Drawdown 4,0/3,5 ≈ 1,14 gegen 1,0/1,0 = 1,0, bei n = 120 bzw. 40 – der Unterschied ist klein und ohne Unsicherheitsangabe nicht rangtauglich. Richtige Anzeige: A „ohne Wertung", B und C getrennt mit n, Kostenstatus und Drawdown. Das Beispiel zeigt nur die Logik, keine echte Größenordnung.

## 4. Faire Benchmarks

- Gleiche Kapitalbasis, Zeitfenster, Währung und Kostenmodell je Spalte; Modell-/Demo-/Replay-Ledger getrennt kennzeichnen (Quelle: `BTC-FOCUS-…-2026-12-03.md`).
- Passive Vergleichsgrößen im selben Fenster: Cash, Buy-and-Hold des gehandelten Assets, risikoangeglichen (gleiche Volatilität/Exponierung); bei Delta-neutral zusätzlich nur-Funding und nur-Basis-Kontrolle.
- Kosten: Gebühren (Audit: 8 bp je Seite im Daytrader-Modell), Slippage-Stresstest (V4 Stage A: +5 bp je Fill), Funding explizit.
- Mindeststichprobe und Unsicherheit je Zeile; „nicht berichtet" ≠ 0.

## 5. Kosten- und Freigabegrenzen

- Nur Paper/Demo; keine Live-Ausführung (`STATUS.md`, `research/PAPER-BOT-EDGE-RETIREMENT-2026-10-04.md`). PASS-Stufen („PROSPECTIVE PAPER ONLY", „LIVE BLOCKED") bleiben in der App sichtbar und nicht rangbildend.
- Neue Forschung erst ab 2027-01-01T00:00Z mit vorab registrierten Fenstern und Release-Receipt (`research/rolling-2027/README.md`). Aktuelle Testdaten bleiben evaluator-only; die App darf keine Zwischen-PnL der Kohorte zeigen. Operative Paperkonten nur zur Beobachtung.
- Keine Zusatzkosten, keine neuen Datenquellen, keine Änderung an M19.183 oder laufenden Bots durch dieses Dokument. Freigaben und Geld liegen bei Christoph.

## 6. Drei falsifizierbare Vorschläge

1. **Mindest-n und Kostenstatus als Pflichtfelder.** Hypothese: Bei Ausschluss von Zeilen mit n < 30 oder ungeklärten Kosten/Funding ändert sich die Top-3 der Rangliste. Falsifiziert, wenn die Top-3 unverändert bleibt. Prüfung: Zeilenfilter auf den vorhandenen Berichten, ohne Neuberechnung.
2. **Stufenanzeige statt Rang.** Hypothese: Ordnung nach Gate-Stufe (Entdeckung, Holdout, Prospektiv, Live blockiert) plus Stichprobe ergibt eine andere Reihenfolge als die Netto-PnL-Rangliste. Falsifiziert, wenn beide Ordnungen identisch sind. Prüfung: Abgleich mit den Ergebnisdateien in `research/*-RESULT.md`.
3. **Varianten-Zähler je Kohorte.** Hypothese: Wird die Zahl gesichteter Varianten (nach `HISTORICAL_TRIAL_LEDGER_20261015.md`: 12 Ergebnisse, unvollständig) ausgewiesen, fällt der Anteil „klar positiver" Zeilen nach einfacher Mehrfachtest-Korrektur unter den Anteil unkorrigierter Zeilen. Falsifiziert, wenn nach Korrektur kein Eintrag sein Vorzeichen oder Gate-Ergebnis ändert. Prüfung: vorab in der Registrierung festlegen, nur an Daten ab dem registrierten Fenster.

## 7. Offen

- iOS-Rangliste und `a0ca3470…` lesen (Zugriff auf #3104-Branch), danach F1–F3 gegen den Code prüfen.
- Belegen oder entfernen: „JB19", „RF"-Berichte, die hier nicht vorliegen.
