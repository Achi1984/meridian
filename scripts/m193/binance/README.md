# M19.19–24 · Marktproxy und Kaufvolumen

[Binance Vision](https://data.binance.vision/) liefert historische USDT-Kerzen für Spot und USD-M Perpetual je Basiswert. [Prüfsummen und Zeilenzahlen](manifest.json) beziehen sich auf die erzeugten NumPy-Dateien. Der Abruf erfolgt ohne Börsenschlüssel. Die Sperre greift ab Mitternacht am 01.01.2027 in Wien.

| Märkte | Erste Kerze UTC | Letzte Kerze UTC | Viertelstunden je Serie |
|---|---|---|---:|
| ALGO, ETH, BTC | 01.01.2024 00:00 | 20.12.2026 23:45 | 104.160 |
| ENA | 01.05.2024 00:00 | 20.12.2026 23:45 | 92.544 |

Die acht Zeitreihen enthalten 810.048 Zeilen ohne Lücken oder Wiederholungen. Im gemeinsamen Abschnitt mit #2613 stimmen alle sechs Volumenreihen von ALGO, ETH und ENA über je 35.040 Viertelstunden exakt überein. BTC kommt als Marktproxy hinzu. Die Auswahl der drei Handelsmärkte war bereits durch frühere Versuche geprägt.

Die Spalten time, open, close, volume und buy enthalten UTC-Öffnungszeit in Millisekunden, Anfangs- und Schlusskurs sowie Gesamtvolumen und aggressives Kaufvolumen in Basiseinheiten. Der Quotient buy/volume misst den Anteil der durch Käufer ausgelösten Umsätze. Nullvolumen hat keinen definierten Kaufanteil. In allen vier Perpetual-Reihen betrifft dies am 28.10.2024 die vier Intervalle ab 20:00, 20:15, 20:30 und 20:45 UTC. Die Spotreihen enthalten keinen solchen Fall. Die Rohwerte bleiben unverändert.

Der Import prüft die Zeitgrenzen jeder Kerze. Spot verwendet ab Januar 2025 Mikrosekunden, zuvor wie die Futures Millisekunden. Für jeden Markt werden Monatsarchive bis November 2026 und zwanzig Tagesarchive für Dezember verwendet. Vor der Verarbeitung vergleicht der Import die 432 ZIP-Archive mit den SHA-256-Angaben des Anbieters.

## Reproduktion

Im aktuellen Verzeichnis mit Python 3.12, NumPy und curl vor dem Jahreswechsel in Wien starten. Der Cache liegt außerhalb des Repositorys.

```sh
python fetch.py /tmp/m193
python rebuild.py /tmp/m193
python -B -m unittest -q
```

Der erste Aufruf lädt fehlende Archive samt Prüfsummendateien. Der zweite bricht ab, falls eine Quelle fehlt, ein Zeitraster abweicht oder der erzeugte Datenstand von der hinterlegten Prüfsumme abweicht.
