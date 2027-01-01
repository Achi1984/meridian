# QF71–74: synthetische Gegenprüfung der Minutenabdeckung

Diese reine Python-Referenz verwendet ausschließlich übergebene, synthetische
Beobachtungen. Sie startet keinen Sammler und liest keine Markt- oder Paperdaten.
Test: `python -m unittest discover -s research/qf71-copilot -p 'test_*.py'`.

Das halboffene Intervall `[start, end)` muss an UTC-Minuten beginnen und enden.
Zeitzonenbewusste Aufnahmezeitpunkte werden in UTC umgerechnet und ihrer
Aufnahmeminute zugeordnet. Die sieben getrennten Reihen stehen für ALGO- und
WLD-Markpreis und -Buch sowie drei Paper-Arme. Für jede Reihe und Minute zählt
die zeitlich erste Aufnahme, unabhängig von Reihenfolge oder Überlappung der
Läufe. Bei exakt gleicher Aufnahmezeit entscheidet die Eingabereihenfolge; ihre
zuverlässige Festlegung liegt beim Aufrufer. Eine ungültige Erstaufnahme bleibt
ungültig, auch wenn eine spätere gültig ist. Fehlende Minuten werden nicht
aufgefüllt. Das Ergebnis enthält je Minute Zustand, Aufnahmezeit und Lauf sowie
je Reihe gültige, ungültige, fehlende und doppelte Aufnahmen. Eine gepaarte
Minute verlangt gültige Erstaufnahmen in allen sieben Reihen.

Die Prüfung einer vollständigen Woche ab 04.01.2027 umfasst 10.080 Minuten;
frühere Zeiträume dienen nur der Technik. Das `valid`-Merkmal ist eine
synthetische Eingabe, kein Nachweis für Quellzeit, Buchqualität oder die
höchstens fünf Minuten alte Paperquelle. Ebenso beweisen 10.080 synthetische
Paare weder tatsächliche Abdeckung noch Ausführbarkeit: echte Fills und Slippage
bleiben unbekannt. Die Referenz verändert keine Handelsregeln oder Positionen.
