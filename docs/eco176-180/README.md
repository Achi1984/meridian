# Meridian · ECO176–180 · 28.12.2026, 16 Uhr Wien

**Entscheidung für Christoph bis 31.12.2026 um 18 Uhr Wien** – Kein zusätzliches Kapital. Beide Paperkonten unverändert beobachten. Keine Zusammenlegung. Die Journalpreise sind rückwirkende Modellpreise. Keine Ableitung neuer Handelsregeln. Entwicklungsstichtag 30.11.2026. Dezember ausschließlich Betriebsdiagnose.

## ECO176 · Fehlendes Paar

Der [erneute OKX-Abruf](https://static.okx.com/cdn/okx/match/orderbook/pro/L2/400lv/daily/20261228/ALGO-USDT-SWAP-L2orderbook-400lv-2026-12-28.tar.gz) ergab HTTP 404 NoSuchKey. Das gemeinsame Signal vom 28.12. um 10.15 Uhr Wien fehlt für beide Laufzeiten im L2-Vergleich. Paper 120 +11,82 und 240 −11,93 USDT. Kein Ersatz und kein automatischer Abruf. Beide Konten um 16 Uhr ohne offene Position.

## ECO177 · Zeitkette

Je GitHub-Job wurden der erste sichtbare Logzeitpunkt, die Ausgabe der Befehlszeile und das Ergebnis mit dem Journal verbunden. Aus dem ersten Checkout stammen fünf unterschiedliche Code-Commits. raw180 enthält die Zeittripel, Commitzuordnung und Auszüge aus scripts/reversal120/paper.py und scripts/reversal240/paper.py. Bei allen 22 Ereignissen liegt observed_until eine Viertelstunde nach dem Modellzeitpunkt. Für die verwendete Kerze verlangt der Code weitere 90 Sekunden Puffer. Die Mindestzeit von 16 Minuten 30 Sekunden gilt für die nachträgliche Buchung in diesem Ablauf. Ein möglicherweise früher erkennbares Signal ist damit zeitlich nicht belegt.

| Laufzeit und Vorgang | Fälle | Modell bis Ergebnis | Nach Ablauf des Puffers bis erste Logzeile | Erste Logzeile bis Ergebnis |
|---|---:|---:|---:|---:|
| 240 Einstieg | 5 | 24 min 44 s | 8 min 07 s | 5,59 s |
| 240 Ausstieg | 5 | 25 min 10 s | 8 min 36 s | 4,45 s |
| 120 Einstieg | 6 | 26 min 52 s | 10 min 18 s | 4,46 s |
| 120 Ausstieg | 6 | 27 min 00 s | 10 min 24 s | 5,76 s |

Mediane separat gerundet, daher nicht additiv. ALGO180.csv zerlegt jede Zeile exakt in Millisekunden. Die Restzeit vor der ersten Zeile lässt sich ohne Sollstart, Einreihung und Archivverfügbarkeit keiner einzelnen Ursache zuordnen. Kein Empfangs-, Order- oder Fillzeitpunkt gemessen. Die 18 ausgewerteten L2-Zeitpunkte folgen der unveränderten ECO167-Modellvorgabe mit einer Sekunde Mindestabstand nach dem Ergebnis.

## ECO178 · Deckung

Zwei getrennte Paperkonten mit je 1.000 USDT, keine nachgewiesene Börsenhinterlegung. Die volle gleichzeitige Deckung der gebuchten Nominalwerte einschließlich Kaufgebühr hätte 2.001,40 USDT erfordert. 11,25 von 20,75 aktiven Stunden liefen beide Positionen gleichzeitig. In der L2-Teilmenge mit ganzen Kontrakten beträgt die Spitze 1.999,36 USDT. Keine Garantie gleichzeitiger Liquidität. Weder Höhe noch Sicherheit einer Reserve sind daraus ableitbar.

Für eine tatsächliche Marginrechnung fehlen zugeordnete Kontoart, Hebel, Risikostufe, Markpreisverlauf und Belege zu Sicherheiten, offenen Orders und sonstigen Positionen. Siehe [OKX-Marginregeln](https://www.okx.com/en-us/help/futures-margin-calculation-rules). Kein angenommener Hebel und keine Übertragung aus anderen Demokonten. coverage180.json lässt fehlende Werte offen.

## ECO179 · Wirtschaftlichkeit in USDT

| Papierkonto | Abschlüsse | Brutto | Gebühren und Funding | Vor übrigen Kosten |
|---|---:|---:|---:|---:|
| 240 | 5 | 41,31 | 7,04 | 34,27 |
| 120 | 6 | 32,04 | 8,43 | 23,62 |

Der jeweilige Restbetrag wäre im beobachteten Zeitraum zugleich die Schwelle für weitere Kosten bis zum Nullergebnis. Für Infrastruktur, Daten, KI, Arbeitszeit und Steuern fehlen zuordenbare Abrechnungen. Keine Monatsprognose. Keine Hochrechnung zum Echtgeldhandel.

| Nur L2-abgedeckte Fälle | Papier netto | Einstiegspreiseffekt | Ausstiegspreiseffekt | Menge | Kostenänderung | L2 netto |
|---|---:|---:|---:|---:|---:|---:|
| 240, vier | 46,2063 | +25,0773 | +2,3087 | +0,1111 | −0,1072 | 73,5962 |
| 120, fünf | 11,8004 | +25,2256 | +25,4134 | +0,1012 | −0,1211 | 62,4195 |

Preiseffekte zum simulierten Umfang, Mengeneffekt zum Journalpreisunterschied. Die Differenz enthält Marktbewegung und Ausführungseffekte. Sie ist kein kausaler Gewinn durch Wartezeit. Nur vier identische Einstiegssignale auf zwei Tagen, dort 1,32 USDT Unterschied zugunsten 240. Kein belastbarer Sieger.

## ECO180 · Offene Abnahme

1. Codex hat alle 22 Zeitketten, 18 Buchzeitpunkte und beide Kapitalspitzen separat abgeglichen. Nächster Beleg ist das fehlende Tagesarchiv mit unveränderter Methodik.
2. Claude soll Zeitkette und Preisdifferenzen anhand der Originale mit eigenem Code prüfen. Copilot soll Deckung und Kostenabgrenzung unabhängig prüfen. Beide externen Abnahmen sind offen.
3. Ohne Vollkosten, risikogleichen Vergleich und Erfüllung der bisherigen statistischen Hürden keine Freigabe. M19.183 bleibt eingefroren und 2027 gesperrt. Kein Merge oder neuer Dienst. Entscheidung ausschließlich durch Christoph.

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
