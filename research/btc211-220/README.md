# BTC211–220 · BTC-Phase bei positivem BTC20

Vorab #3703, auf #3696. Januar bis November je Jahr, UTC. Alle 173 Signale 2022 liegen unter oder auf dem 200-Tage-Mittel. Ein Ausschluss dieses Jahres allein ist kein Nachweis einer stabilen Filterwirkung.

| Jahr | ALGO darüber / gesamt | DOT darüber / gesamt |
|---|---:|---:|
|2022|0 / 99|0 / 74|
|2023|59 / 64|51 / 55|
|2024|115 / 119|88 / 91|
|2025|85 / 86|52 / 53|
|2026|30 / 62|36 / 64|

BTC211–214 prüfen 241 Monatsarchive aus Binance USD-M über SHA256 und Zeitachsen. Die Long-Kalender aus BTC190 und BTC210 bleiben einschließlich der 120-Minuten-Sperre erhalten. DOT mit Modell-Tick 0,001 für alle Jahre. Historische Tickwechsel sind nicht abgesichert. Der Abgleich der DOT-Preise und beider Kostensätze für 2026 mit BTC210 ist bestanden.

BTC215–218 verbinden die ältere ALGO-Serie und DOT mit dem übergeordneten Trend. Letzte BTC-Tageseröffnung strikt vor Signal gegen das Mittel der letzten 200 inklusive dieser Eröffnung. Einstieg eine Minute nach Signal. Keine Freigabe zusätzlicher Signale nach Filterung. phase.csv enthält den Kalender, new.csv die zusätzlichen Modellpreise für QT541. Die Vorjahre sind rückblickende Diagnosen.

BTC219. Copilot #3707 bei 56b646e6, alle 767 Zuordnungen identisch. Wiederholung der drei CSV-Dateien bytegleich.

BTC220. Optionaler lokaler Einzelprozess auf Basis von BTC210. Bei Verbindungsverlust erneuter Versuch nach 1 bis 60 Sekunden, Sitzungslücken bleiben sichtbar. Kein automatischer Dienst. Maximal 24 Stunden pro Aufruf, 64 MiB pro SQLite-Hauptdatei zuzüglich temporärem Journal. Bei voller Datenbank Abbruch ohne Löschen. Nur dedizierte Datei mit einem Schreiber. Meldungen sind Stichproben. Kein Rückschluss auf vollständige Liquidationsvolumina. Tests für Verbindungsfehler und Speichergrenze mit synthetischen Daten.

Python 3.11+, pandas, numpy und curl. Der optionale Logger benötigt websockets 16. Kein Schlüssel. Ab Branchwurzel ausführen.

```sh
cd research/btc211-220
python phase220.py
python -m unittest
```
