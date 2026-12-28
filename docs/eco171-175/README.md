# Meridian · ECO171–175 · 28.12.2026, Datenstand 14.45 Uhr Wien

**Entscheidungsvorlage für Christoph bis 31.12.2026 um 18 Uhr Wien** – Kein neues Kapital, keine Zusammenlegung und keine Aktivierung. ALGO 240 und 120 bleiben unveränderte Beobachtungen. Dezember dient allein der Betriebsprüfung. Entwicklungsende 30.11.2026. Keine neuen Varianten oder Parameter.

## ECO171 · Fehlendes Orderbuch

Der erneute [Abruf des OKX-Tagesarchivs](https://static.okx.com/cdn/okx/match/orderbook/pro/L2/400lv/daily/20261228/ALGO-USDT-SWAP-L2orderbook-400lv-2026-12-28.tar.gz) lieferte HTTP 404 NoSuchKey (raw175/missing.xml). Von 21 Abschlüssen aller vier Laufzeiten haben 18 beide Buchsegmente. Ein Fall bei 60 Minuten überschreitet das feste Budget. 17 sind paarweise auswertbar. Am 28.12. fehlen die Abschlüsse für 60, 120 und 240. Keine Ersatzkurse. Nächster Schritt bei Verfügbarkeit ist die getrennt versionierte Ergänzung mit der unveränderten ECO167-Regel.

## ECO172 · Abhängigkeit und Ausführungsmodell

| Abdeckung | ALGO 120 | ALGO 240 | Differenz 240 minus 120 |
|---|---:|---:|---:|
| Paper, 6 bzw. 5 Abschlüsse | +23,62 | +34,27 | +10,66 |
| Paper, 5 gemeinsame Signale | +25,39 | +34,27 | +8,88 |
| L2, 5 bzw. 4 abgedeckte Fälle | +62,42 | +73,60 | +11,18 |
| L2, 4 gemeinsame Signale | +72,27 | +73,60 | +1,32 |

USDT, Differenzen vor Rundung. ALGO175.csv enthält die Paare. Elf Paperbuchungen stammen von sechs Startzeiten. Vier von fünf Paaren haben dasselbe Vorzeichen. Beide Positionen liefen 11,25 von 20,75 aktiven Stunden gleichzeitig. Im L2-Modell liegen vier gemeinsame Signale auf nur zwei Tagen, je zwei Siege. Der zusätzliche 120er-Fall erklärt 9,85 USDT der L2-Differenz. Beim fehlenden Paar vom 28.12. um 10.15 Uhr liegen die Paperwerte mit +11,82 und −11,93 weit auseinander. Kein belastbarer Sieger.

L2 wie ECO167 mit ganzen Kontrakten, erstem Buch nach Logzeit plus einer Sekunde, 7 Basispunkten je Seite und Funding. Weder echte Fills noch garantierte gemeinsame Liquidität. Einzelne Logzeiten sind verschieden, daher zählt capital175.json unter starts im L2-Abschnitt Ausführungszeitpunkte. Die Zuordnung zu Signalen erfolgt über Laufzeit und laufende Nummer. Keine Vollkostenrechnung einschließlich Steuern, Infrastruktur und Arbeitsaufwand.

## ECO173 · Gleichzeitig benötigte Deckung

| Umfang der geschlossenen Fälle | Spitze inklusive Einstiegsgebühr | Mindeststart bei Wiederverwendung realisierter Ergebnisse |
|---|---:|---:|
| Paper je Laufzeit 120 oder 240 | 1.000,70 | 1.000,70 |
| Paper 120 und 240 | 2.001,40 | 2.001,40 |
| Paper alle vier Laufzeiten | 4.002,80 | 4.002,80 |
| L2 nur neun abgedeckte Einzelpositionen 120 und 240 | 1.999,36 | 1.998,80 |

Hypothetische volle Nominaldeckung ohne Hebel in USDT. Das Paperjournal startet je Konto mit 1.000 und reserviert den Nominalwert nicht als reale Margin. Bei der ersten gemeinsamen Eröffnung am 22.12. um 10.30 Uhr fehlen für volle Deckung auf zwei Konten zusammen 1,40. Bei gleichem Zeitstempel wird zuerst geschlossen. Mindeststart ist der maximale Fehlbetrag nach abgeschlossenen Ergebnissen und fälligem Funding. Positionsgrößen bleiben konstant gemäß Journal. Für 480 allein erhöht unterjähriges Funding das Minimum von 1.000,7000 auf 1.000,7046. Die separate Journalprüfung verrechnet Funding beim Ausstieg. Im L2-Teilsatz mindern frühere Gewinne den Startbedarf. Keine Ableitung eines sicheren Mindestkontos, tatsächlicher Börsenmargin oder Verlustpuffer.

Zum Stichtag sind 60, 120 und 240 ohne offene Position. Nur 480 ist seit 10.15 Uhr offen, mit 1.000 Nominalwert und 1.027,62 Kontowert einschließlich Bewertung. Die offene Position zählt nicht als Abschluss und erhöht die bereits erreichte Spitze aller vier Konten nicht.

## ECO174 · Getrennte Verwahrung

Sechs synthetische Tests prüfen Normalfall, gemeinsames Zurücksetzen zweier Dateien, Dienstausfall, Unterbrechung, veraltete Fortschreibung und erneute Initialisierung. Der dritte Prüfnachweis liegt nur im Arbeitsspeicher. Er setzt eine vertrauenswürdige, separat verwaltete Instanz voraus. Keine dauerhafte Sicherung installiert. Bei Abweichung keine neue Reservierung zulassen. Ein lokaler Schreibvorgang kann bereits erfolgt sein. Für eine spätere Abnahme müssen separate Rechte, dauerhaft monoton gespeicherte Versionen, unabhängige Sicherung und Wiederanlauf nachgewiesen werden. Wiederherstellung nur aus versionierter Kopie mit Ereignisabgleich gegen den externen Stand und unabhängiger Bestätigung. Bei fehlendem Nachweis gesperrt lassen.

## ECO175 · Offene Abnahme

- Codex – Journale separat nachgerechnet. ECO170 prüft Buchsegmente, die zusätzliche L2-Gegenrechnung prüft Nominalwerte, Kosten, Überlappungen und Funding anhand der exportierten Werte.
- Claude – Rohdaten, Zeitbezug und Kapitalspitzen unabhängig ab Originalen bestätigen. Offen.
- Copilot – Rücksicherung und Ausfallfälle unabhängig mit künstlichen Daten prüfen. Offen.
- Christoph – Keine Freigabe empfohlen. Vollkosten, risikogleicher Vergleich und statistischer Nachweis offen. M19.183 bleibt eingefroren. Versuchszahl und Mindestdauer ungeklärt. 2027 bleibt gesperrt. Keine automatische Wiedervorlage oder Aktivierung.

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
