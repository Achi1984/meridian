# QF178–180 · Gewinn und Verlust unabhängig zerlegen (#3432)

Reine Rechenhilfe, keine Handelsregel, keine Konten. E = Nettoergebnis früh, L = spät.

* Entgangener Gewinn `max(0, L − max(0, E))`, vermiedener Verlust `max(0, min(0, E) − L)`.
* Gegenrichtungen: `gain_reduction = max(0, max(0,E) − max(0,L))`, `loss_reduction = max(0, min(0,L) − min(0,E))`.
* Identität: `E − L = (gain_reduction − missed_profit) + (avoided_loss − loss_reduction)`. Eine Erholung aus dem Verlust zählt nur oberhalb von Null als entgangener Gewinn, der Rest steht in `loss_reduction`.
* Fehlende oder nicht endliche Werte ergeben überall `None`.

Prüfen in diesem Verzeichnis: `python3 -B -m unittest`.
