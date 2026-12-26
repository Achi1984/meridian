# M19.105–109 · ALGO und der tatsächliche Zeitplan

[Vorabplan Takt](https://github.com/Achi1984/meridian/issues/2673) · [Konten](https://github.com/Achi1984/meridian/issues/2675) · [Wochen](https://github.com/Achi1984/meridian/issues/2676)

**Entscheidung** Keine Änderung der Paperbots. Die Verzögerung bei einem gleichzeitigen Signal erklärt die Unterschiede der Modelle kaum. Eine pauschale Verschiebung aller Verkäufe um fünf Minuten überschätzt die Häufigkeit dieses Sonderfalls.

## M19.105 bis M19.107

Die private Abfrage timing.sql misst Abstand zum Viertelstundenbeginn, Kursalter und Spread. Messung bei einem Lauf ohne Signal belegt keine Ausführung. Rohdaten bleiben privat.

Der Writer startet in Minute eins. Erkennt er ein Signal, wartet er auf Minute fünf und liest den Markt erneut. Erst dann verarbeitet er Ausstiege vor Einstiegen. Die Simulation verwendet einen identischen Signalzeitpunkt als Näherung für diese Wartebedingung. Die erste Abfrage selbst ist historisch unbekannt. Spätere Änderungen eines Signals, Sekundenverzug, tatsächliche Tiefe und verpasste Läufe sind nicht rekonstruierbar.

Bei 123 Signalzeiten gab es bei den Verkäufen von Control (115) und OI (112) keine Kollision. Bei Adaptive (114) traf der Ausstieg des Signals vom 02.05.2022 um 22:30 UTC nach sechs Stunden auf ein neues Signal. Der spätere Preis brachte rechnerisch 0,79 USDT mehr als Minute eins. Eine Beobachtung erlaubt keine Prognose. Je Konto musste einmal wegen fehlenden Volumens auf einen späteren Open gewartet werden. Alle ließen sich bis Minute sechs bewerten. Die 341 Verkäufe enthalten Überschneidungen zwischen Konten.

## M19.108 und M19.109

Je Konto 1.000 USDT, höchstens 1.000 USDT je Position, Zehnerlose, Gebührenreserve, Funding bis Verkauf. Die M19.78-Ausstiegsentscheidungen bleiben eingefroren. Alle Beträge sind kumulierte Nettoergebnisse in USDT. Der Drawdown verwendet nur realisierte Kontostände und kann zwischenzeitliche Verluste unterschätzen. 7 und 14 Basispunkte gelten pro Seite. Die letzte Spalte entfernt die fünf größten ISO-Wochenergebnisse nach Verkaufszeit UTC bei 14 Basispunkten, ohne die restlichen Positionen neu zu dimensionieren.

| Signalzeitraum | Konto | 7 bp | Drawdown 7 bp | 14 bp | 14 bp ohne Top 5 |
|---|---|---:|---:|---:|---:|
| 2022–26 | Control | 661,71 | 13,62 % | 495,73 | −39,68 |
| 2022–26 | OI | 1.035,76 | 11,03 % | 876,88 | 133,32 |
| 2022–26 | Adaptive | 1.044,19 | 11,25 % | 882,47 | 135,80 |
| 2026 neu gestartet | Control | 142,92 | 7,83 % | 106,18 | −55,08 |
| 2026 neu gestartet | OI | 103,81 | 8,71 % | 66,95 | −81,59 |
| 2026 neu gestartet | Adaptive | 128,79 | 8,21 % | 92,05 | −49,85 |

2026 umfasst nur 26 Verkäufe je Konto in 21 Wochen. Auch bei 7 bp ist der Rest ohne die fünf stärksten Wochen in allen Varianten negativ. Die Historie endet im Dezember 2026. Keine Freigabe für Echtgeld oder Neugewichtung.

## Reproduktion

Mit dem eingefrorenen Archiv aus README.md. cadence.json hält die Budgets zum Vergleich konstant. capital.json führt die Konten fort. Beide Archivläufe lieferten identische Ergebnisse. Die unabhängige [Claude-Referenz](https://github.com/Achi1984/meridian/actions/runs/52007766646) prüft ausschließlich die Zeitregel an synthetischen Fällen. Für den letzten Befehl den Pfad zur separaten Referenz anpassen.

    python -m unittest test_cadence
    python cadence.py /path/scripts/m198 /tmp/m194/ALGO_bars.json /tmp/m195/paths
    python capital.py /path/scripts/m198 /tmp/m194/ALGO_bars.json /tmp/m195/paths
    PYTHONPATH=/path/research/m19106_claude python cross106.py
