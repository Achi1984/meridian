# RA01–30 · unabhängige Kontrolle #3963 (Claude)

Eigene Implementierung `ra3963.py` (nur Standardbibliothek), nur bekannte Entwicklungsdaten, keine Handelsfreigabe.
Daten: #3944 Commit 6d0c4cea003fab960472739abaca878771a01d57, `research/ttf330/{market330,re134,nav}.csv` per GitHub API (Prüfsummen in `data/SHA256SUMS`).
Vier Reihen TTF135, ALGO120, WLD, RE134 und sechs Paare. Je 2024–2026 Wochen 27–47 ab erstem Montag, wöchentlich fest gleichgewichtet, 1000 USDT Neustart je Jahr.
Ziel je Bein = Gewicht × (Vermögen − Gebühr), Gebühr = 0,0007 bzw. 0,0021 × Summe |Ziel − abgedrifteter Bestand|, exakt gelöst. Start aus Cash und Endverkauf zahlen. Wochen-DD inklusive 1000 und Endverkauf.
Kostenpfad 7 bp nutzt die Reihen „7“/base, 21 bp „21“/stress (Spalten mit 3).
Ausgabe: `netto.csv`, `drawdown.csv`. Ausführen: `python3 ra3963.py`, `python3 -m unittest`.
Nicht enthalten: Vergleich mit dem Lead-Ergebnis und die ME/EV-Module.
