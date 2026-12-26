# M19.101–104 · Ausstiegsqualität bei ALGO

Die private Funktion algoobserver v4 ergänzt ab der ersten erfolgreichen Ausführung den Beobachtungsverlauf. Writer, Konten, Zeitplan, Einstiegs- und Ausstiegsentscheidungen bleiben unverändert. Kein Zugriff ab Jahreswechsel Wien. Keine rückwirkenden Änderungen an Proben.

## Was pro abgeschlossenem Paar messbar ist

M19.101 trennt den Brutto-Preiseffekt des Verkaufs in den Kursunterschied der beiden Ausstiegshorizonte und den Rest am Paper-Horizont. Referenz ist jeweils der erste gehandelte Minuten-Open im abgeschlossenen Sieben-Minuten-Fenster. Ein späterer erster Umsatz wird mit benchmark_after_fill markiert. Er dient nur dem nachträglichen Vergleich.

M19.102/103 teilen den Rest im Feld quote_parts auf. Alle Werte haben das Vorzeichen des Beitrags zum Paper-Ergebnis und sind in USDT angegeben.

| Feld | Rechnung mit Paper-Menge q |
|---|---|
| horizon_usdt | q × (Open am Paper-Horizont − Referenz-Open beim Verkauf) |
| move_usdt | q × (Kursmitte beim Verkauf − Open am Paper-Horizont) |
| spread_usdt | q × (bester Geldkurs − Kursmitte) |
| depth_usdt | q × (simulierter Verkaufspreis − bester Geldkurs) |

Die Kursbewegung ist keine isolierte Messung der Netzwerklatenz. Gebühren, Funding, Einstieg und Menge bleiben getrennt. Nur das Buch des Writers mit exakt derselben Ausführungszeit zählt. Der Kurs darf höchstens zehn Sekunden alt sein. Die spätere Beobachterstichprobe ersetzt ihn nie. Fehlende Zuordnungen bleiben null im JSON. pairs, split_pairs und quote_pairs zeigen die Abdeckung. Summen fehlen bei unvollständiger Zerlegung. Bei Fehlern in M19.101 bleibt der bisherige Vergleich als Rückfall verfügbar. Die Felder horizon_error und quality_error weisen entsprechende Fehler aus.

## M19.104 · Historischer Stresstest

[Vorabplan #2670](https://github.com/Achi1984/meridian/issues/2670) · [Ergebnisse](tails.json). Änderung des Nettoergebnisses bei fünf Minuten späterem Verkauf. Unveränderte Auswahl, Budgets, Entscheidungen, 7 Basispunkte pro Seite. Die letzte Spalte entfernt die fünf größten positiven und fünf größten negativen Änderungen nach Rang je Gruppe.

| Konto | Zeitraum | Schlechter | Gesamt USDT | Ohne Extreme USDT |
|---|---|---:|---:|---:|
| Control | 2022–26 | 61/115 | −27,18 | −7,95 |
| OI | 2022–26 | 62/112 | −45,46 | −31,35 |
| Adaptive | 2022–26 | 67/114 | −87,38 | −55,40 |
| Control | 2026 | 18/26 | −12,97 | −11,68 |
| OI | 2026 | 17/26 | −4,35 | −6,65 |
| Adaptive | 2026 | 20/26 | −29,76 | −20,58 |

Adaptive reagierte in dieser Stichprobe besonders empfindlich. Die 2026-Gruppe enthält nur 26 Verkäufe pro Konto. Der Test hält die Folgegeschäfte fest und misst weder erreichbare Kontorenditen noch tatsächliche Ausführungsverluste. Kein Anlass, die Handelsregeln anzupassen.

Reproduktion mit den Archiven aus dem README und Python mit neon_functions 0.1.0 für die Integrationstests. tails.py prüft die M19.98-Summen und den archivierten Eingabefingerabdruck. Zeitraum nach Signaljahr UTC. p10 ist der Rang aufgerundet aus 10 % der Fallzahl.

    python -m unittest
    python tails.py /path/scripts/m198 /tmp/m194/ALGO_bars.json /tmp/m195/paths

Für das private Funktionspaket zusätzlich zum M19.100-Paket horizon.py und quality.py einschließen.
