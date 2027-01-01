# BTC201–210 · Früherer ALGO-Kontrollzeitraum

Vorab #3686 auf #3684. Der zusätzliche Zeitraum widerlegt eine durchgehend positive Wirkung des Direkteinstiegs. 2022 und 2023 zusammen ergeben die 42 Volumensignale −172,93 USDT bei direktem Einstieg. Kein Einsatz. Historischer Rücktest, keine unabhängige Vorwärtsprüfung.

| Jan–Nov | BTC positiv | Davon ≥5× | Direkt ≥5× | Doppelte Kosten direkt | Maker-Kerze ≥5× |
|---|---:|---:|---:|---:|---:|
|2022|99|20|−251,07|−278,92|−236,44|
|2023|64|22|78,15|47,27|−11,92|

BTC201–204 prüfen 95 Monatsarchive, ergänzen bei alten Kerzen fehlende Spaltennamen ohne Änderung der Daten und nutzen das Signal aus BTC190 unverändert. Letzte abgeschlossene Viertelstunde mit mindestens fünffachem Basisvolumen gegenüber dem Median der 96 vorherigen Kerzen. Nur positiver BTC-Zustand. Kauf eine Minute nach geplantem Termin, aktiver Verkauf 120 Minuten später, 1.000 USDT Nominal je Einstieg, keine Wiederanlage. Direkt 7 bp je Seite, Limit 2 bp Kosten bei 2 bp Preisabstand, Tickannahme 0,00001 mit striktem Durchhandeln. Stress verdoppelt Kosten. Funding wie BTC180. Das Kerzenmodell liefert keine garantierten Fills oder Teilmengen.

BTC205–207 vergleichen in years.csv auch alle BTC-positiven Termine und die übrigen. Ohne den besten Tag bleiben 2023 beim direkten Volumenarm 6,85 und bei doppelten Kosten −21,18. 2022 bleibt negativ. Die Schwelle entstand aus späterer Forschung. Die ältere Historie dient zur Gegenprobe. Exakte Preise für DOT und XRP stammen aus BTC200. bridge.py erstellt prices.csv aus dessen lokaler events.csv nach Abgleich mit panel.csv. Diese Datei ist für QT521 beigefügt.

BTC208–210 bereiten die lokale Erfassung von Liquidationsmeldungen vor. [Binance USD-M Market Streams](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/ws-streams/market) über den öffentlichen forceOrder-Stream. Nur BTC, ALGO, DOT und XRP gegen USDT. SQLite speichert Handels-, Ereignis- und Empfangszeit, Rohmeldung und Sitzungsgrenzen. Nur exakt identische JSON-Inhalte werden dedupliziert. Kumulative Mengen nicht als einzelne Ausführungen summieren. Zwei Verbindungen über 12 und 120 Sekunden wurden beendet. Keine passende Meldung im Test, Speicherung mit Testdaten geprüft. Die Stichprobe ist kein lückenloser Liquidationsverlauf. Bei Abbruch endet das Programm. Keine Hintergrundaktivierung. Copilot #3690 lieferte die unabhängige Kaufvolumenprüfung für QT521.

## Reproduktion ab Branchwurzel

Python 3.11+, pandas, numpy, curl. Die ersten Läufe laden öffentliche Archive und prüfen Prüfsummen.

```sh
cd research/btc201-210
python history.py
python -m unittest
# Optional zur Neuerzeugung der Übergabe
(cd ../btc191-200 && python expand.py)
python bridge.py
```

Der optionale Logger benötigt websockets (getestet mit 16.0). Keine Schlüssel oder kostenpflichtigen Daten. Ein ausdrücklich gestarteter Lauf endet nach 1 bis 3.600 Sekunden zuzüglich Verbindungsaufbau und Abbau. Beispiel für eine lokale Minute mit `python liquidations.py /tmp/meridian-sample.sqlite 60`.
