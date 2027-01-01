# QF155–157 · Unabhängiger Abgleich gemeinsamer Minuten (#3416)

Reine Testhilfe, lesend. `common_minutes.py` zählt auf dem halboffenen UTC-Minutenraster [begin, end) die Minuten, die alle drei Arme beobachtet haben, und die längste gemeinsame Ausfallserie (mindestens ein Arm fehlt, Ränder eingeschlossen). Die Tests vergleichen mit einer unabhängigen Bitlisten-Referenz (300 Zufallsfälle, Seed 155) und festen Fällen für Randlücken und Wochenende. Kein Bot, keine Optimierung, kein Eingriff in M19.183 oder Konten.

Lokal im Verzeichnis: `python3 -B -m unittest`.
