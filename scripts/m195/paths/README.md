# M19.39 · Minutendaten zu den 123 ALGO-Rohsignalen

[OKX ALGO-USDT-SWAP](https://www.okx.com/api/v5/market/history-candles?instId=ALGO-USDT-SWAP&bar=1m&after=1647892800000&limit=300) liefert pro Signal drei Abfragen mit 300, 300 und 121 abgeschlossenen Kerzen. Der Zeitstempel in Millisekunden bezeichnet die Eröffnung in UTC. Jede Datei beginnt am ersten möglichen Einstiegszeitpunkt nach dem Signal. Die erste Fünfminutenbeobachtung verwendet die Indizes 0 bis 4. Index 5 beginnt unmittelbar danach. Eine Position ab Index 5 über 240 Minuten endet am Open von Index 245.

Die [Prüfsummen](panels.csv) umfassen je 721 Zeilen. Die letzte Minute dient als möglicher Ausstiegskurs nach zwölf Stunden. Insgesamt ergeben sich 88.683 Zeilen mit 80.760 eindeutigen Minuten. Überlappende Fenster stimmen in allen Feldern überein. 674 Zeilen enthalten keinen Umsatz. Alle 31.488 Eröffnungskurse der ersten 256 Minuten stimmen exakt mit den hinterlegten Fenstern aus M19.36 überein. Das Skript prüft die Kalenderfolge und die Preise und Volumina aller 5.904 vollständigen Viertelstunden gegen die Daten aus M19.29. Für die Aggregation zählen die tatsächlich gehandelten Minuten. Ist die erste Minute umsatzlos, kann die Viertelstunde mit dem Kurs der ersten Transaktion beginnen. Die Minutendaten selbst bleiben unverändert.

Alle 615 Beobachtungen in den ersten fünf Minuten weisen positive Umsätze auf. Für die beiden verzögerten Varianten sind einzelne mögliche Ausstiege nicht durch Umsatz in der jeweiligen Minute belegt. Betroffen sind das Signal vom 16.04.2025 um 17:45 UTC bei +245 Minuten und das Signal vom 08.01.2026 um 15:45 UTC bei +246 Minuten. Bei 480 Minuten Haltedauer kommt das Signal vom 10.06.2023 um 18:00 UTC hinzu. Ein positiver Minutenumsatz belegt keine Ausführung zum Eröffnungskurs.

## Reproduktion

Vor 01.01.2027 in Wien mit Python 3.12 und curl. Unter /tmp/m194 liegen die Datei ALGO.json und die 123 Dateien in one aus dem [vorigen Lauf](../../m194/README.md). Sowohl die Quelldateien als auch die erzeugten Reihen werden gegen hinterlegte Prüfsummen abgeglichen. Der Cache liegt außerhalb des Repositorys.

```sh
python download.py /tmp/m194 /tmp/m195
python check.py /tmp/m194 /tmp/m195
python -B -m unittest -q
```
