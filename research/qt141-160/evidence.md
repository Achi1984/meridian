# QT146–150 · ALGO 120

[Quellenextrakt](evidence_inputs.json) und [Berechnung](evidence150.json) zu [#3512](https://github.com/Achi1984/meridian/issues/3512). Alle Zeiten UTC.

**QT146** · Am 01.01.2027 um 13:15 enthält der [V12.61-Kontostand](https://github.com/Achi1984/meridian/blob/b69c18c0c9ec8d5e39d136086fed628d9458e1a7/state.json) neun Abschlüsse und keine offene Position. Seit QT126 sind 15 Minuten und keine weiteren Abschlüsse hinzugekommen.

**QT147** · Neun [Buchungsdateien](https://github.com/Achi1984/meridian/tree/b69c18c0c9ec8d5e39d136086fed628d9458e1a7/events) gemäß [Quellenliste](../qt41-60/exits.csv) neu gelesen. Menge mal Preisänderung abzüglich 7 Basispunkten auf beide Umsätze und abzüglich des vorzeichenbehafteten Fundings ergibt in Summe +68,42 USDT. Die Rechnung bestätigt das Modellkonto.

**QT148** · Alle 18 Zeitpunkte und Referenzpreise stimmen mit [QT126](../qt121-140/legs140.csv) überein. Modell bis Protokoll im Median 26,93 Minuten beim Kauf und 26,98 beim Verkauf. Die Protokollzeit belegt keine Orderannahme. Die letzte Protokollierung war am 30.12.2026 um 10:56:31.

**QT149** · Zwei jüngste abgeschlossene TS81-Stichproben aus der geprüften Laufliste für 15feb1c0. Beide betreffen den 01.01.2027, beide ohne Signal. Der zweite Zeitpunkt liegt nach dem Kontoauszug. Die Proben dienen nur der Tiefenkontrolle. Je Messung wurde die am besten Briefkurs für 1.000 USDT mögliche ganze Kontraktzahl über die sichtbaren Briefseiten bewertet. Ein Kontrakt entspricht zehn ALGO.

| TS81-Lauf | Spread bp | Kontrakte | Preisstufen | Kaufwert vor Gebühren USDT |
|---|---:|---:|---:|---:|
| [13:15](https://github.com/Achi1984/meridian/actions/runs/53143704480) | 0,90 | 903 | 4 | 999,6006 |
| [13:30](https://github.com/Achi1984/meridian/actions/runs/53145245681) | 4,47 | 894 | 8 | 1.000,2556 |

**QT150** · Beide Momentaufnahmen liegen nach allen Buchungen. Zu 0 von 18 Vorgängen ist ein zeitgleicher ausführbarer Gegenkurs oder eine Börsenausführung belegt. Ausführungsnetto und Kelly-Größe bleiben offen. Der zweite theoretische Kauf überschreitet schon vor Gebühren den Betrag von 1.000 USDT. Zwei Momentaufnahmen erlauben keine Schätzung der allgemeinen Liquidität.

Im Verzeichnis research/qt141-160 mit Python 3.11+ zuerst `python -m unittest test_evidence150`, dann `python evidence150.py`. Der Quellenextrakt enthält state.json, die neun ungekürzten Ereignislisten nach Dateipfad und je TS81-Probe den Messzeitpunkt, den ALGO-Abschnitt von sample.json und die SHA256-Prüfsumme des zugehörigen ZIP-Archivs.
