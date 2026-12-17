# Claude Lead – Arbeitsregeln (ab 17.12.2026)

Entstanden aus dem Selbstaudit vom 17.12.2026. Gilt für Claude als Lead von MERIDIAN.

## Vor jedem Agent-Start oder jeder Agent-Änderung (cubrik-Demo)
1. Testlauf (`test_agent`) ohne Fehler.
2. Limits prüfen: Positionen pro Instrument (inkl. fremder Agents auf demselben Instrument), Tagesverlust, Hebel, Margin-Modus.
3. Hebel ohne Stop höchstens 2x. Liquidationsabstand ≥ 40 % vom Einstieg.
4. Kein Start ohne vorregistrierten, bestandenen Backtest (#2105) und ohne Christophs Freigabe.

## Backtests
- Bei Kerzen, in denen Stop und Ziel beide erreicht werden, gilt immer der ungünstigere Ausgang.
- „Bestanden“ wird erst gemeldet, wenn das unabhängige Review keinen Defekt gefunden hat.
- Jede Strategie hat vorab Abbruchregeln (#2105, Kommentar vom 17.12.2026).

## Merges
- FINAL_MERGE_STATUS erst posten, wenn `merged == true` per REST bestätigt ist.
- Kleine UI-Änderungen bündeln: ein PR statt mehrerer, CI und Review laufen sonst je 30 min.
- Vor dem PR lokal mindestens die betroffenen Tests plus `v11-terminal-entry`, `v11-paper-cockpit-chrome` und `v11-agent-status-chrome` laufen lassen.

## Dashboard
- Nach jedem Deploy die Handyansicht prüfen (Workflow „Dashboard mobile check“, Screenshots als Artifact).
- Texte für das Handy: ein Satz pro Hinweis, höchstens 90 Zeichen.

## Fakten
- Infrastruktur nicht aus alten Notizen übernehmen, sondern im Repo prüfen. Stand 17.12.2026: Backend auf Northflank (aus `main`), Datensammler als GitHub Actions, Daten im Branch `paper-dashboard-data`.
- Bilanz immer auch ohne Ausreißer-Trades ausweisen (Full Risk).
