# M19.08 · OKX ALGO-USDT-SWAP

Aufruf vor 2027 (Wien) mit Python 3.12 aus diesem Ordner mittels `python download.py /tmp/m19-okx`. Der Ordner dient als lokaler Cache. Keine privaten Schlüssel, Orders oder Änderungen am Betrieb. Der Abruf endet bei einem Fehler. Nur Daten mit der hinterlegten Prüfsumme werden als annual.json ausgegeben.

21.12.2025 00:00 bis 20.12.2026 23:45 UTC. 117 Seiten des öffentlichen OKX-Endpunkts history-candles für 35.040 bestätigte Viertelstunden, Volumen in Kontrakten. 1.095 Fundingzeitpunkte im Achtstundenraster. Die API funding-rate-history allein lieferte am 26.12. nur 268 Zeitpunkte. Die fehlenden Werte stammen aus dem [offiziellen Monatsarchiv](https://www.okx.com/historical-data), dort Funding, SWAP, ALGO-USDT, Dezember 2025 bis Mai 2026 und Juni bis November 2026. [Beispiel November](https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/202611/ALGO-USDT-SWAP-fundingrates-2026-11.zip?v=1001). Alle 207 überlappenden Raten stimmen überein. Das API-Fenster wandert, daher kann die Anzahl der Überschneidungen bei späteren Abrufen abnehmen.

Mit dem vorliegenden Abruf wurde der lokale Neuaufbau aus dem Cache geprüft. Der Abgleich mit Artefakt 17409008188 ergab 5.760 identische OHLCV-Zeilen und 180 identische Fundingwerte. Diese 60 Tage sind Teil des Jahres. Die Zeitreihe belegt weder historische Spreads noch erzielbare Ausführungspreise.

SHA-256 annual.json `4128f5f4d1730e23bffa98c56763257ad1abede4f88f4fc27d7a6ec0a52028af`.
