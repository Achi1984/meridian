# Gegenrechnung zu #2783 · M19.211–230

Die fünf unabhängigen Tests in `test_control240.py` bestanden am 27.12.2026 mit Python, pandas 2.2.3 und NumPy. Die 27 verwendeten CSV-Dateien aus `scripts/m19100` stimmten als Git-Blobs mit dem Stand `79f79776782610a80e74b5300d5ad0e0cfb3dfdc` überein. Alle Tests laufen offline, ohne Import der analysierten Modelle.

Aus dem Verzeichnis dieser Datei mit `M19_DIR=/pfad/zum/repo/scripts/m19100 M19_CACHE=/tmp python -B test_control240.py -v` ausführen. Die vollständige Gegenrechnung benötigt die bereits vorhandenen M19-Caches mit Monatsarchiven, CHECKSUM-Dateien und den fünf Liquidationsdateien in m194ctx. Ein fehlender Cache bricht den jeweiligen Test ab. Die beiden Tests `Control.test_loss` und `Control.test_book` benötigen nur die eingecheckten CSVs.

| Prüfung | Umfang und Ergebnis |
|---|---|
| Verlustwochen | 12 Basiskonten und ihre halben Varianten aus 3.536 Verkäufen. Wochensalden, gemeinsame Verluste, Netto, Abzug der besten fünf Wochen und realisierter Drawdown der Basiskonten stimmen. Beiträge von sechs Trendkonten in allen 72 Zeilen bestätigt. Die Phasensummen stimmen mit den Konten überein. Einstiegsphasen und ursprüngliche Signalerzeugung wurden hier nicht neu bestimmt. |
| Carry | 354 verschiedene Monatsarchive für BTC und ETH von Jänner 2022 bis November 2026 gegen die lokalen SHA-256-Begleitdateien geprüft. 16 Konten mit 1.794 Wochenabschlüssen einschließlich Kontrollen, je 21 Abrechnungen im Abstand von acht Stunden. Alle 806 gefilterten Abschlüsse zeitlich und netto einzeln bestätigt. In allen 16 Fällen negativ. Funding nutzt weiterhin den Perpetual-Open als Näherung für den Markpreis. |
| Kurssturz | Aus den Spotarchiven 8 Szenarien und 162 Abschlüsse inklusive Kostenvarianten bestätigt. Die 14-bp-Ergebnisse ohne die besten fünf Wochen bleiben überall negativ. Je Coin fehlen früh fünf Viertelstunden, fünf weitere haben kein Volumen. |
| Liquidationen im Teilarchiv m194ctx | 568 Meldungen in fünf Dateien, ausschließlich ALGO. Die ergänzende BTC- und ETH-Stichprobe aus M18 ist separat in sample240.csv erfasst. |
| Ausführung | Alle 24 Bücher liegen nach dem letzten der 123 Signale einschließlich fünf Minuten Wartezeit und einer Minute Vergleichsfenster. Spread, Stichprobenabstand und angezeigte Beträge aus den kompakten Buchdaten bestätigt. Keine Schätzung von Fills, Latenz oder ausführbarer Tiefe. |

Die Toleranz beträgt für gerundete Geldsummen aus den kompakten CSVs höchstens 0,00005 USDT und für die ungerundeten Carry- und Kurssturzrechnungen 0,0000001 USDT. Alle Ergebnisse beziehen sich auf dieselbe Historie und begründen keine Freigabe.
