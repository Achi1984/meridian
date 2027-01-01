# BTC291–300 · Marktphasen der Signale von QT700

Vorab #3863 auf #3846. Unveränderte Strategie, keine Auswahl nach Ergebnis. Die Ertragszuordnung befindet sich in QT720. Alle Zeiten UTC. Der unabhängige Zeitraum 2. Januar bis 31. März 2027 aus #3817 beginnt erst nach diesem Stand vom 1. Januar.

## BTC291–294 · Daten und Zeitgrenze

71 Binance-USD-M-Monatsarchive für BTC-Tagesopens von Januar 2021 bis November 2026 mit SHA-256-Prüfung. Je Januar bis November 2022–25 als historische Gegenprüfung, 2026 als ursprünglicher Auswahlzeitraum. 41 ALGO-Long- und 85 XRP-Short-Signale einschließlich Nichtausführungen. Der Einstieg liegt eine Minute nach Signal. Bei Signalen um Mitternacht ist das Open des neuen Tages ausgeschlossen.

## BTC295–298 · Trend und mögliche Gegenbewegungen

Für alle Signale neu geprüft wurden das letzte Ausbrechen des Tagesopens aus den vorangegangenen 20 Opens seit dem Vorjahresdezember und der Vergleich zum Mittelwert der letzten 200 bekannten Opens. ALGO erfordert oberen Ausbruch und Open über Mittel, XRP unteren Ausbruch und Open höchstens auf dem Mittel. Die zusätzliche Diagnose aligned vergleicht das zuletzt bekannte Open mit dem 20 Tage früheren. Gleichstand zählt als fehlende Bestätigung. Sie verändert keinen Auftrag. 40 von 41 ALGO- und 80 von 85 XRP-Signalen haben diese Bestätigung. Die geringe Zahl an Gegenbeispielen erlaubt keine belastbare Filterentscheidung.

## BTC299–300 · Reproduktion

Python 3.12, pandas 2.2.3, numpy 2.3.5 und curl. Im Verzeichnis research/btc291-300 ausführen.

    python phase300.py
    python -m unittest
    git diff --exit-code -- pins.txt phase.csv

Gegen Copilot #3868 bei 8a0f1f53ed8469e098119c02690884b4f42ec0f3 für alle 126 Fälle geprüft. Mit phase_ref.py in PYTHONPATH wiederholen.

    python -c "from phase_ref import phase; from phase300 import run; run(phase)"
