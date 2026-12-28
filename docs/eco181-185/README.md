# Meridian · ECO181–185 · 28.12.2026

**Entscheidungsvorlage für Christoph** – Keine Kapitalausweitung und keine operative Änderung. Die Vorgängerläufe enthalten für alle elf ALGO-Einstiege bereits den erforderlichen Kerzenstand. Die Erzeugung und der Empfang eines Signals zu diesem früheren Zeitpunkt sind unbelegt. Dezember wird ausschließlich zur Betriebsdiagnose genutzt. Entwicklungsgrenze 30.11.2026, M19.183 eingefroren und 2027 gesperrt.

## ECO181 · GitHub-Wartezeiten

Für jeden der 22 Jobs stammt die Lauf-ID aus der Artefaktadresse im Joblog. In der Actions-Ansicht wurde der sichtbare Auslöser „Triggered via schedule“ mit Sekundenauflösung ausgelesen. [Beispiellauf](https://github.com/Achi1984/meridian/actions/runs/51027893035). Alle IDs stehen in ALGO185.csv. Die erste Runner-Zeile und das Ergebnis stammen aus den jeweiligen Joblogs. Über alle 22 Ereignisse lagen zwischen Auslösung und erster Zeile im Median 8,55 Sekunden (6,30 bis 22,54), zwischen Auslösung und Ergebnis 13,82 Sekunden. Keine isolierte Messung der Warteschlange. Die statistischen Dezimalstellen erhöhen die Zeitauflösung der Quelle nicht.

| Einstieg, getrennte Mediane | 240 Minuten | 120 Minuten |
|---|---:|---:|
| Anzahl | 5 | 6 |
| Modellzeit bis vorherige Ausgabe | 9 min 44 s | 11 min 54 s |
| Vorherige Ausgabe bis Einstiegsbuchung | 14 min 56 s | 15 min 18 s |
| Modellzeit bis Einstiegsbuchung | 24 min 44 s | 26 min 52 s |
| Auslösung bis erste Zeile | 9,09 s | 7,89 s |

Die beiden Zeitpläne liegen in allen fünf Quellständen bei Minute 05/20/35/50 für 240 und 09/24/39/54 für 120. Der erste reguläre Termin nach Ende der Einstiegsbar plus 90 Sekunden liegt damit 20 bzw. 24 Minuten nach Modellzeit. Gegen diesen Referenztermin lagen 20 Auslösungen später und die beiden Einstiege vom 28.12. früher. Der konkrete ursprünglich vorgesehene Termin eines verzögerten Laufs ist unbekannt. slot_delta ist ein vorzeichenbehafteter Vergleich und keine Queue-Dauer. Intervalle in Millisekunden. metrics185.json enthält je Kennzahl Anzahl, Minimum, Median und Maximum.

## ECO182 · Signalempfang

Die letzte Ledger-Revision aus jedem Job wurde über die Commit-Nachricht dem vorigen Lauf zugeordnet. Marktstand, nächste Bar und Fingerabdruck des vorigen Logs stimmen mit dem Kontrollpunkt überein. Alle elf Vorgänger der Einstiege waren ohne Position. Die archivierte Regel liest die 97 zurückliegenden Bars, die Schleife behandelt den neuen Einstieg erst mit der folgenden abgeschlossenen Bar. Die Vorläufe belegen Datenabdeckung. Sie garantieren weder einen früheren handelbaren Preis noch eine Ersparnis von 15 Minuten.

receipt185.py prüft ausschließlich künstliche Meldungen. Pro Laufzeit und Kerzengrenze sind Abschluss der Eingangsdaten, Dateneingang, Signalerzeugung und Signalempfang getrennt mit Quelle, Version und Uhrunsicherheit erforderlich. Fehlende Stufen bleiben offen. Konflikte, Revisionen, Zeitüberschneidungen und Bereichsfehler werden abgewiesen. Keine Verbindung zu Bots, Börsen oder Zeitplänen. Kein dauerhafter Speicher oder Echtheitsnachweis. In allen realen Zeilen bleibt signal_received_ms leer. Für eine spätere Abnahme müssen die vier Nachweise unabhängig verifiziert und eine akzeptable Latenz vorab begründet werden.

## ECO183 · Datenabdeckung

[OKX-Tagesarchiv 28.12.](https://static.okx.com/cdn/okx/match/orderbook/pro/L2/400lv/daily/20261228/ALGO-USDT-SWAP-L2orderbook-400lv-2026-12-28.tar.gz) erneut HTTP 404 NoSuchKey. Das gemeinsame fünfte Signal bleibt ohne L2-Paar. Keine Ersatzkurse und keine automatische Wiederholung.

## ECO184 · Kapital und Verlustreserve

Im eingefrorenen ECO160-Auszug von 21 V12-Paperkonten beträgt das Startkapital zusammen 33.000 USDT. Modellierte Spitze des offenen Nominals 22.777,43 USDT am 23.12. um 00.30 Uhr Wien. Mit Eintrittsgebühren und wiederverwendbaren realisierten Ergebnissen beträgt der rechnerische gemeinsame Deckungsbedarf 22.795,55 USDT. Bei separater Deckung ergeben die einzelnen Höchstwerte zusammen 25.972,54 USDT. 14 Konten überschreiten allein durch die Einstiegsgebühr ihre anfängliche volle Deckung um je 0,70 USDT.

Gleichzeitige Ausstiege gehen vor Einstiegen. Funding wird beim Ausstieg berücksichtigt. Kein realer gemeinsamer Topf. Unterschiedliche Endzeiten, offene Positionen und fehlende untertägige Sicherheiten begrenzen die Aussage. Der größte Rückgang des realisierten Ergebnisses von 757,75 USDT ist weder eine sichere Reserve noch zur Deckungsspitze zu addieren. Börsenmargin und Liquidationsrisiko bleiben unbekannt.

## ECO185 · Wirtschaftlichkeit und Entscheidung bis 31.12. um 18 Uhr Wien

verify185/ranking.csv sortiert nach realisiertem Nettoanteil am Startkapital, Konten ohne Abschlüsse zuletzt. Stand je Konto am 28.12. zwischen 01.00 und 14.30 Uhr Wien. 76 Abschlüsse ergeben −642,09 USDT nach 92,03 Gebühren und 1,72 Fundinggutschrift. Lediglich die vier eigenständigen ALGO-Konten sind positiv, zusammen +97,96. 13 Konten negativ, vier ohne Abschlüsse. Maker108 hat mit −222,82 den größten absoluten Verlust. Kein synchrones Gesamtportfolio, keine Annualisierung und keine Vollkostenrechnung. WLD separat mit 18 Abschlüssen und +11,51. MR07–10 separat mit 500 offenem Nominal. Keine vergleichbaren vollständigen Kontojournale für V2–V5 und Cubrik in diesem Auszug.

- Priorität bleibt die Dokumentation der Signalzeit anhand getrennter Belege. Keine Anpassung der Zeitpläne oder der Strategien.
- Zwei separate Codex-Prüfungen decken die Zeitrechnung und die Kapitalauswertung ab. Claude soll Zeitquellen und Vorläufe unabhängig prüfen, Copilot die Empfangstests und Kapitalrechnung. Beide externen Abnahmen offen.
- Keine Freigabe. Die bisherigen statistischen Hürden, vollständige Kosten und risikogleicher Vergleich bleiben erforderlich.

## Reproduktion aus dem privaten ZIP mit Python 3.11+ und Zeitzonendaten

    sha256sum --quiet -c SHA256SUMS
    python -B end165/timeline.py | cmp - ALGO165.csv
    python -B end170/accounting.py | cmp - rows170.json
    python -B end170/independent170.py | cmp - verify170/result.json
    python -B end170/compare.py | cmp - summary170.json
    python -B end170/compare.py --csv | cmp - ALGO170.csv
    python -B end170/review.py
    python -B end170/test170.py
    python -B end170/retest.py
    python -B raw105/freeze-183/verify.py raw105/src
    python -B end160/year.py | cmp - year160.json
    python -B end175/capital.py | cmp - capital175.json
    python -B end175/independent175.py | cmp - verify175/result.json
    python -B end175/l2.py | cmp - verify175/l2.json
    python -B end175/reconcile.py | cmp - ALGO175.csv
    python -B end175/test175.py
    python -B end180/check.py | cmp - verify180/result.json
    python -B end180/job.py | cmp - verify180/job.json
    python -B end180/audit180.py | cmp - totals180.json
    python -B end180/audit180.py --csv | cmp - ALGO180.csv
    python -B end180/coverage180.py | cmp - coverage180.json
    python -B end185/clock.py | cmp - metrics185.json
    python -B end185/clock.py --csv | cmp - ALGO185.csv
    python -B end185/cross185.py | cmp - verifyclock185/result.json
    python -B end185/capital185.py | cmp - verify185/result.json
    python -B end185/capital185.py --csv | cmp - verify185/ranking.csv
    python -B end185/test185.py
