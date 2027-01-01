# Unabhängiger Test der Gewinnkonzentration (#2329)

Offline, synthetische Wochenreihen, Standardbibliothek. Kein Bezug zu Konten, Bots oder Daten ab 2027.

- **Top-k-Stress** (`top_k_stress`): Anteil der k besten Wochen am positiven PnL, Mittelwert ohne sie, optionaler Kostenabzug je Woche vor dem Ranking.
- **Block-Bootstrap** (`circular_block_bootstrap`): zirkulär, Block 4, 10000 Ziehungen, Seed 2329, 95 %-Intervall des Mittelwerts auf der Kalenderachse.
- **Lücken** sind `None`, keine Nullwochen. Sie bleiben im Block, zählen aber nicht im Mittelwert. Nullfüllen würde den Mittelwert verwässern; Löschen würde Blöcke verbinden, die nicht benachbart sind.
- **Überlappende Trades** (`weekly_from_trades`): PnL wird gleichmäßig auf die Haltewochen verteilt, Summe bleibt erhalten. Wochen sind dadurch abhängig, daher Blöcke statt iid. Ein einzelner langer Trade wirkt wöchentlich breit gestreut; `top_trades_share` zeigt die Konzentration auf Trade-Ebene und ist zusätzlich nötig.
- **Robustheit** (`robust`): Untergrenze > 0, jeder Zeitblock > 0, bei doppelten Kosten ohne Top 5 > 0.

Grenzen: Der Top-5-Test allein erkennt Lotterie-Profile, aber keine Konzentration in überlappenden Trades. Bei kurzen Reihen (< ca. 40 Wochen) ist das Intervall breit und die Aussage schwach. Der Kostenstress hier ist ein pauschaler Wochenabzug, nicht die bp-Rechnung pro Trade und Seite aus #2329.
