# ECO86–90 · Offline-Prüfung · 28.12.2026

Python 3.11+ im privaten Prüfarchiv. Der GitHub-Zweig enthält nur Prüfcode. Keine Einrichtung, Orders oder Aktivierungen. M19.183 eingefroren. 2027 gesperrt. Entwicklung endet 30.11.2026, Dezember nur Betriebsprüfung.

    sha256sum --quiet -c pins90.txt
    (cd end90 && python -B -m unittest)
    python -B end90/control.py | cmp - results90.json

ECO86 verwendet den archivierten Stand proof/algo.txt und die vier protokollierten Läufe. In diesem Programm wird die Eröffnung t erst verarbeitet, wenn die Kerze vollständig vorliegt. Die 90 Sekunden kommen vor der Abrundung auf 15 Minuten zum Abzug. Daten im vorherigen Lauf belegen keine tatsächliche Entscheidung.

ECO87 verarbeitet für den bestehenden WLD-Short alle Aktualisierungen zum ersten Börsenzeitpunkt strikt nach Signalbeobachtung plus der früheren Annahme von einer Sekunde. 405 ganze Kontrakte als Tiefenvergleich. Keine nachträgliche Positionsänderung. Der spätere erste Handel ist kein Orderbuch. Quellen im Paket

- https://static.okx.com/cdn/okx/match/orderbook/pro/L2/400lv/daily/20261227/WLD-USDT-SWAP-L2orderbook-400lv-2026-12-27.tar.gz
- https://www.okx.com/api/v5/market/history-trades?instId=WLD-USDT-SWAP&type=2&after=1798418176147&limit=100
- Frühere Spezifikation aus ECO41–45. Zeitgenaue Vertragsgültigkeit offen.

ECO88 nutzt die Cubrik-Demoabrechnungen und den heutigen Regeltext. Nominal aus Teilmengen mal Einstiegskurs. Die Margin ist eine Näherung. Die Obergrenze betrifft nur künftige eigene CFD-Einstiege.

ECO89 zählt abgeschlossene Long-Modellpositionen nach Instrument und exakt gleichem Einstieg in Millisekunden. Überschneidungen sind keine Schätzung statistischer Unabhängigkeit. Bei offenen Positionen werden zusätzlich Richtung, Größe und Einstiegskurs verglichen.

ECO90 belässt die Freigabe gesperrt. Für jede spätere Entscheidung bleiben vollständige Kosten, unabhängige Reproduktion und die bisherigen statistischen Hürden erforderlich.
