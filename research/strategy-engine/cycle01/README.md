# Zyklus 1 · Wie Kosten die Positionsgrößen von PF173 verändern

[Vorabplan #3948](https://github.com/Achi1984/meridian/issues/3948) auf 45165153114925115fc77e8d30304db438ac0a36. Ein historischer Vergleich, keine neue Handelsregel. Beide Rechnungen belasten jede Ausführung mit dreifachen Kosten. Nur die zweite verwendet diese Kosten bereits für die Rangfolge der Märkte in den folgenden 30 Tagen. Signale und Funding bleiben unverändert.

| Fenster | Feste Belegung | Neue Rangfolge | Differenz | Größenänderung | Hinzu | Entfallen |
|---|---:|---:|---:|---:|---:|---:|
| PF182 2024–26 | 11,583 | 18,691 | +7,108 | +6,674 (35) | +0,434 (1) | 0 |
| PF184 23+D24+D25 | −23,934 | −30,924 | −6,990 | −7,210 (5) | +0,344 (3) | −0,123 (1) |
| PF186 2024 | −19,984 | −19,914 | +0,070 | +0,070 (17) | 0 | 0 |
| PF188 2025 | 42,095 | 42,542 | +0,447 | +0,013 (3) | +0,434 (1) | 0 |
| PF190 2026 | −10,528 | −3,937 | +6,591 | +6,591 (15) | 0 | 0 |

USDT, gerundet. Klammern zählen betroffene Ausführungen. Die überlappenden Fenster nicht addieren. In allen fünf statischen Basisläufen bleiben die Belegungen identisch.

35 geänderte Größen erklären rund 94 % der Verbesserung im Hauptfenster. Der Effekt kehrt sich im Zusatzfenster um. 2024 und 2026 bleiben negativ. Keine Auswahl einer Kostenvariante oder Freigabe auf dieser Grundlage.

## Reproduktion

Im vollständigen Repository im Ordner research/strategy-engine/cycle01 mit Python 3.10+ erst `python3 -m unittest`, dann `python3 audit.py` ausführen. Die Rechnung verwendet das bestehende Replay von Guide810. Der Abgleich prüft je Start, Coin und Ende die Nettoänderung. Bei den entfernten Trades wird das alte Ergebnis abgezogen. result.json enthält pro Beitragsart Anzahl und vorzeichenbehaftete USDT. Unabhängige Referenzen separat in #3949 und #3950.
