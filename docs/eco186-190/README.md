# Meridian · ECO186–190 · 28.12.2026

**Vorlage für Christoph bis 31.12.2026, 18 Uhr Wien** – Keine Kapitalausweitung, keine Änderung von Zeitplänen oder Handelsregeln. ALGO 240 und 120 unverändert beobachten. Die frühere Verfügbarkeit der Eingangsdaten ist belegt. Für einen Empfangsnachweis und einen ausführbaren Nettovergleich fehlen Belege. Entwicklung endet am 30.11.2026. Dezember ausschließlich Betriebsdiagnose der bereits verbuchten Ereignisse.

## ECO186 und ECO187 · Frühester belegter Datenstand

Elf frühere Ausgaben der Paperjobs decken sechs unterschiedliche ALGO-Zeitpunkte ab. Für jeden Zeitpunkt enthält das private Paket 97 bestätigte OKX-Viertelstundenkerzen unmittelbar vor der Modellzeit und die relevanten Fundingwerte. raw190/urls.json dokumentiert die Abrufe. Die Prüfung umfasst das im Quellcode normalisierte Datenformat einschließlich Volumen und signierter Fundingwerte. Nicht genutzte Rohfelder sind vom ursprünglichen Fingerabdruck nicht erfasst.

Für jede Buchung wurden Vorgängerjob, Befehlszeile, Ergebnis und der vom Folgelauf ausgecheckte Ledger-Commit verbunden. Die vollständigen Zustände stimmen überein. Der Prüfwert passt in 11 von 11 Fällen. Die unveränderte Bedingung ist jeweils erfüllt. Die zweite Rechnung nutzt Dezimalzahlen und eine eigene Medianberechnung. Beide verwenden dieselbe Datenquelle. Es wurde keine alternative Regel getestet.

| Laufzeit | Einträge | Von Modellzeit bis Nachweis im Vorgängerlog | Von dort bis Buchung |
|---|---:|---:|---:|
| 240 | 5 | 9 min 44 s | 14 min 56 s |
| 120 | 6 | 11 min 54 s | 15 min 18 s |

Separate Mediane, gerundet. Die Modellzeit entspricht dem Ende der letzten benötigten Kerze und dem Beginn der Einstiegsbar. Die Daten lagen spätestens beim vorherigen Logeintrag vor. Die Uhrzeit der ersten Veröffentlichung, eines tatsächlich erzeugten Signals und seines Empfangs ist unbekannt. Die bisherige Buchung wartet auf eine weitere vollständige Bar mit Puffer. ALGO190.csv enthält die Einzelbelege in UTC-Millisekunden, fehlende Signalzeiten bleiben leer. Am 28.12. um 10.15 Uhr Wien lagen die Daten für ALGO 240 spätestens um 10.19.00,075 Uhr vor. Die Buchung erschien um 10.32.46,180 Uhr. Für den [OKX-L2-Tag](https://static.okx.com/cdn/okx/match/orderbook/pro/L2/400lv/daily/20261228/ALGO-USDT-SWAP-L2orderbook-400lv-2026-12-28.tar.gz) ergab der erneute Abruf HTTP 404. Es gibt keine Schätzung früherer Ausführungsergebnisse.

## ECO188 · Empfangsprüfung nur mit künstlichen Ereignissen

relay.py ergänzt den ECO185-Entwurf um feste Quellrollen, Ereignis-ID, Bindung an einen Datenprüfwert und Wiederherstellung aus einer geprüften Kopie. Die vier Stufen sind Datenabschluss, Dateneingang, Erzeugung und Empfang. Identische Wiederholung bleibt wirkungslos. Konflikte, Tausch der Quellrolle, geänderte Datenversion und unvollständige Ketten führen zu Fehler oder fehlendem Zeitnachweis. Ein separater, aktueller Prüfwert ist Voraussetzung. Keine dauerhafte Verwahrung, keine Authentifizierung der Herkunft, keine Aufzeichnung im Betrieb. Der Entwurf sendet keine Orders. Für eine spätere Abnahme fehlen unabhängig kalibrierte Uhren, Originalquittungen, Wiederherstellungsnachweis und vorab festgelegte Zeitgrenze. Kein Start ohne ausdrückliche Freigabe.

## ECO189 · 76 geschlossene V12-Buchungen im ECO160-Auszug

21 Konten mit unterschiedlichen Endzeiten am 28.12. zwischen 01.00 und 14.30 Uhr Wien. Beträge in USDT. Positives Funding ist Aufwand, negatives eine Gutschrift.

| Einmalig gezählte Gruppe | Abschlüsse | Netto |
|---|---:|---:|
| Maker108 einschließlich ENA | 24 | −222,82 |
| ENA außerhalb Maker108 | 12 | −216,02 |
| ICP außerhalb Maker108 | 5 | −177,06 |
| Drei Gruppen zusammen | 41 | −615,91 |
| Übrige Buchungen | 35 | −26,18 |
| Gesamt | 76 | −642,09 |

Vor Rundung summiert. Eine ENA-Buchung von −47,28 ist bei Maker108 enthalten. Der Anteil der drei Gruppen am saldierten Verlust beträgt 95,9 %. Die übrigen Buchungen ergeben brutto +23,55, nach 48,98 Gebühren und 0,75 Fundingaufwand −26,18. Am 22.12. um 23.45 Uhr Wiener Zeit starteten vier ENA- und fünf ICP-Positionen, die zusammen −384,32 erzielten. Alle fünf ICP-Abschlüsse beruhen auf demselben Einstieg. Die Zuordnung beschreibt die bestehende Stichprobe. Sie belegt weder dauerhaft schlechte Instrumente noch einen vermeidbaren Verlust. Offene Positionen, Steuern, Infrastruktur und Arbeitszeit sind in diesen Summen nicht enthalten.

## ECO190 · Entscheidung und offene Abnahme

- Keine neuen Varianten oder zusätzliche Kapitalbindung. Auch eine rechnerische Abgrenzung der größten Verlustgruppen ergibt keinen positiven Rest. Das Risiko zeitgleicher Mehrfachpositionen bei der unabhängigen Prüfung priorisieren.
- Claude soll die Vorläufe mit eigenen Rohdaten und eigenem Code prüfen. Copilot soll Empfangsfehler synthetisch und die Verlustabgrenzung unabhängig prüfen. Beide externen Abnahmen sind offen.
- M19.183 bleibt eingefroren. 2027 bleibt gesperrt. Keine Freigabe, keine Automatisierung, kein Merge. Die bisherigen statistischen und wirtschaftlichen Hürden bleiben bestehen.

## Wiederholung im privaten Paket mit Python 3.11+ und Zeitzonendaten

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
    python -B end190/inputs.py | cmp - ALGO190.csv
    python -B end190/independent.py | cmp - verifybars190/result.json
    python -B end190/loss190.py | cmp - verify190/result.json
    python -B end190/test190.py
