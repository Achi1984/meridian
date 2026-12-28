# Meridian · Abschluss ECO196–200 · 28.12.2026

**Empfehlung für Christoph bis 31.12.2026 um 18 Uhr Wien** – ECO-Reihe abschließen. Paperbetrieb unverändert lassen. Keine zusätzliche Kapitalbindung, kein Wechsel der Zeitpläne und keine Aktivierung. Die sichtbare Tiefe spricht an neun Messpunkten für eine ausreichende Momentaufnahme. Die tatsächliche Ausführbarkeit und der Handelsvorteil bleiben offen.

## ECO196–197 · Frühere Momentaufnahmen

| Laufzeit | Abdeckung | Briefstufen für 1.000 USDT, Minimum / Median / Maximum | Mehrkosten des Kaufs gegenüber bestem Brief | Kauf gegenüber Mitte inkl. Gebühr | Sofortiger Kauf und Verkauf |
|---|---:|---:|---:|---:|---:|
| ALGO 120 | 5/6 | 3 / 6 / 8 | 0,34 | 1,10 | 2,17 |
| ALGO 240 | 4/5 | 2 / 5 / 8 | 0,25 | 1,00 | 2,03 |

Beträge sind getrennte Mediane in USDT. Die Spalten enthalten einander teilweise und dürfen nicht addiert werden. Referenz ist das erste vollständige Buch strikt nach der Ausgabe des vorherigen Kontrollpunkts plus einer Sekunde. Der Empfang eines Signals zu diesem Zeitpunkt ist unbewiesen. Das [Tagesarchiv 28.12.](https://static.okx.com/cdn/okx/match/orderbook/pro/L2/400lv/daily/20261228/ALGO-USDT-SWAP-L2orderbook-400lv-2026-12-28.tar.gz) lieferte erneut HTTP 404. Die beiden fehlenden Beobachtungen betreffen denselben Start um 10.15 Uhr Wien. Es verbleiben fünf verschiedene Modellstartzeiten bei neun Buchständen.

Kein einzelner bester Brief deckte die Referenzgröße. Kumuliert wurde sie an allen neun Zeitpunkten erreicht. Die Zahl der Stufen bis 1.000 USDT vor Gebühren stimmt hier jeweils mit der Zahl der Stufen für die größte ganze Kontraktmenge im Budget einschließlich Gebühr überein. Zehn ALGO je Kontrakt. Die zeitgleiche Gegenseite ist eine Liquiditätsmessung ohne Haltedauer. Die Kosten liegen zwischen 1,80 und 2,43 USDT. Gemeinsame Liquidität, Stornierungen, Markteinfluss, weitere Latenz und reale Teilausführungen sind nicht belegt.

## ECO198 · Bereits festgelegte ECO170-Zeitpaare

Gleiche Mengen und gleiche Buchzeiten wie ECO170, getrennt vom früheren Kontrollpunkt. Alle Werte außer der letzten Spalte sind Summen in USDT für die abgedeckten Paare. Gebührenannahme 7 Basispunkte je Seite.

| Laufzeit | Paare | Gebühren | Halbe Spannen beider Seiten | Weitere Preisstufen | Funding | Mittel je Paar inkl. Funding |
|---|---:|---:|---:|---:|---:|---:|
| ALGO 120 | 5 | 7,04 | 0,76 | 2,96 | 0,10 | 2,17 |
| ALGO 240 | 4 | 5,65 | 0,43 | 1,97 | 0,10 | 2,04 |
| Gesamt | 9 | 12,69 | 1,19 | 4,93 | 0,20 | 2,11 |

Die Abweichung vom jeweiligen Mittelkurs enthält die halbe Spanne und die Mehrkosten über mehrere Stufen. Die Bewegung des Mittelkurses während der Haltedauer zählt nicht als Kosten. Die Beträge sind im früheren L2-Netto bereits berücksichtigt. Der Vergleich der beiden Tabellen misst keinen Gewinn durch früheres Handeln.

## ECO199 · Wirtschaftliche Mindestanforderungen

Bei unveränderten Mengen und verdoppelten Gebühren beträgt der Median der Ausführungskosten beider Seiten über die neun Zeitpaare 3,47 USDT vor Funding, bei normaler Gebühr 2,05 USDT. Die doppelte Gebühr ist eine Sensitivität, kein vollständiger Kostenstress oder neuer Budgetlauf. Die beobachteten Kosten sind keine feste Hürde für künftige Trades. Es fehlen eine risikogleiche passive Gegenrechnung, zeitlich getrennte Nachweise, Steuern, Infrastruktur, KI und eigener Aufwand sowie eine belastbare Versuchskorrektur. Keine Freigabe und keine Annualisierung.

## ECO200 · Gesamturteil

- Der eingefrorene ECO160-Auszug umfasst 21 V12-Paperkonten mit unterschiedlichen Endzeiten und 76 Abschlüssen. −642,09 USDT nach dokumentierten Modellkosten. Nach Bereinigung der Überschneidungen entfallen −615,91 auf Maker108, ENA und ICP. Auch die übrigen Abschlüsse summieren sich auf −26,18. WLD und MR bleiben getrennt. V2–V5 und Cubrik sind nicht vollständig konsolidiert.
- Im ECO170-L2-Vergleich bleiben vier identische ALGO-Einstiegssignale auf zwei Tagen mit nur 1,32 USDT Unterschied zugunsten von 240 Minuten. Das reicht für keine Rangfolge. 2.001,40 USDT volle Modellabdeckung beider Konten sind keine nachgewiesene Börsenmargin. Die Risikoprüfung war rein synthetisch.
- Zwei getrennte Codex-Implementierungen gleichen neun frühe Bücher ab. Die späteren Paare werden mit ECO170 abgeglichen. Die externe Prüfung durch Claude und Copilot steht aus. Die nächste sinnvolle Arbeit ist die Prüfung fehlender Originalbelege bei Verfügbarkeit. Keine weiteren Varianten auf der bisherigen Historie.
- Entwicklungsstichtag 30.11.2026. Dezember ausschließlich Betriebsdiagnose. M19.183 bleibt eingefroren und 2027 gesperrt. 50 Quelldateien geprüft. Versuchszahl und Mindestdauer ungeklärt. Ohne gesonderte Entscheidung von Christoph weder Datenerfassung noch Auswertung oder Freischaltung.

## Reproduktion im privaten ZIP

ALGO200.csv enthält für jede Laufzeit und Buchung zwei Zeilen. static bezeichnet das frühere Buch, paired das bestehende Zeitpaar. Leere Felder bei missing sind unbekannt. Kosten200.csv enthält die getrennten Zusammenfassungen. Zeiten in UTC-Millisekunden. Python 3.11+ und Zeitzonendaten. Alle Befehle ab Wurzelverzeichnis.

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
    python -B end195/independent195.py | cmp - verify195/result.json
    python -B end195/books.py | cmp - ALGO195.csv
    python -B end195/test195.py
    python -B end195/economics.py | cmp - economics195.json
    python -B end200/independent.py | cmp - verify200/result.json
    python -B end200/depth.py | cmp - ALGO200.csv
    python -B end200/summary.py | cmp - Kosten200.csv
    python -B end200/test200.py
