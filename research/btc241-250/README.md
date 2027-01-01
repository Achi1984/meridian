# BTC241–250 · Fehlausbruch und Volatilität

Vorab #3748 auf #3736. Der BTC20-Kalender umfasst 898 Termine. Oberhalb des 200-Tage-Mittels bleiben 581, davon 65 in den zusätzlichen Märkten. Das sind Termine vor Prüfung der Ausführung.

| Markt | Zeitraum jeweils Jan–Nov | BTC20 | zusätzlich SMA200 | davon Fehlausbruch | davon ATR-Ausstieg¹ |
|---|---|---:|---:|---:|---:|
|ALGO|2022–26|430|289|133|48|
|DOT|2022–26|337|227|114|47|
|ADA|2026|60|28|16|6|
|XLM|2026|40|21|14|5|
|XRP|2026|31|16|10|4|

¹ Beide Merkmale separat über alle SMA200-Termine gezählt. Überlappungen möglich.

BTC241–243. Geprüfte Kalender aus BTC200 und BTC230, Tagesphase aus BTC230. Altcoin-Minuten und Funding aus den über SHA256 fixierten öffentlichen Binance-USD-M-Archiven der Vorgänger. Bei ALGO und DOT wurde jede Zuordnung zur BTC-Phase abgeglichen. Zeiten UTC. Die zusätzlichen Märkte sind eine historische Übertragungsprüfung auf bereits bekannten Daten.

BTC244–246. Ein Fehlausbruch liegt vor, wenn das Signalhoch das höchste Hoch der 20 vorherigen abgeschlossenen 15-Minuten-Kerzen überschreitet und der Schluss auf oder unter diesem Niveau liegt. Das Signal ist vor dem Einstieg bekannt. Der Vergleichskorb enthält auch Fälle ohne neues Hoch.

BTC247–248. Einfaches Mittel der 14 vor der Signalkerze abgeschlossenen True Ranges. Feste Schwelle zwei dieser Spannen unter dem Signalschluss. Abfragen nur nach abgeschlossenen 15-Minuten-Kerzen bis Minute 105. Verkauf eine Minute nach dem ersten Schluss auf oder unter der Schwelle, sonst nach 120 Minuten Haltedauer. Kein garantierter Stopppreis. Funding nach Einstieg bis einschließlich Verkauf. events.csv liefert die Eingaben für #3749.

BTC249–250. Copilot #3752 bei 2bc18ed6 und Claude #3750 aus Lauf 53196382935 bestätigen alle 898 ATR-Werte bzw. Klassifikationen. Drei lokale Tests, acht Referenztests. Beide CSV-Dateien im zweiten Lauf bytegleich. Keine Aktivierung.

Python 3.11+, pandas, numpy, curl. Erster Lauf lädt öffentliche Archive. Ab Branchwurzel ausführen.

```sh
cd research/btc241-250
python bars250.py
python -m unittest
```

Optional mit atr_ref.py und false_ref.py im Python-Pfad prüfen über `python -c 'from bars250 import run; from atr_ref import atr; from false_ref import failed; print(run(atr,failed))'`.
