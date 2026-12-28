# Meridian · ECO191–195 · Entscheidungsvorlage vom 28.12.2026

**Empfehlung bis 31.12.2026 um 18 Uhr Wien** – Kein neues Kapital, keine Freischaltung, keine Änderungen der Zeitpläne. Für einen ausführbaren Vorteil fehlen Empfangsbelege und Vollkosten. Die folgenden Analysen verwenden ausschließlich bereits protokollierte Betriebsereignisse und künstliche Tests. Entwicklungsende bleibt der 30.11.2026.

## ECO191 · Signalerfassung als isolierter Entwurf

Je Laufzeit, ALGO-Instrument und Kerzengrenze vier Nachrichten getrennt nachweisen. Archiv bestätigt die Eingangsdaten, Leser quittiert den Empfang, Erzeuger meldet das berechnete Signal, Empfänger quittiert es. Jede Nachricht enthält eine eigene ID, den gemeinsamen Datenprüfwert, UTC-Millisekunden, Uhrfehler und Quellrolle. Der Empfänger verwendet die ursprüngliche Kerzengrenze als Schlüssel. Der Zeitpunkt der Zustellung entscheidet ausschließlich über die zeitliche Gültigkeit. Ein fehlender Schritt bleibt unbekannt. Keine Ableitung von Empfangszeiten aus GitHub-Ausgaben.

bridge.py verbindet ausschließlich künstliche Nachrichten aus dem ECO188-Modell mit einer lokalen Budgetkopie. Aus dem separat geprüften Journal werden die früheste und die späteste mögliche Empfangszeit rekonstruiert. Die späteste muss bereits vergangen sein, die früheste darf nicht zu alt sein. Weder diese Zeitgrenze noch die Testbeträge sind als Betriebsparameter festgelegt. Kein Dienst, keine Aufzeichnung, keine Orders. Die Erzeugung eines Signals und seine rechtzeitige Zustellung wurden im Betrieb noch nicht nachgewiesen.

## ECO192 · Sichtbare Liquidität beim früheren Datenstand

Unveränderter ECO120-Zeitbezug. Erstes vollständiges L2-Zeitniveau strikt nach der vorherigen Logausgabe plus einer Sekunde. Die Sekunde ist eine Modellannahme. Zwei Implementierungen rekonstruieren die beste Geld- und Briefseite samt Mengen vorwärts und rückwärts aus den Archivsegmenten. ALGO195.csv enthält elf Zeilen mit UTC-Millisekunden und Kontraktzahlen. Für 120 Minuten sind 5/6, für 240 Minuten 4/5 belegt. Beide fehlenden Zeilen betreffen 28.12. um 10.15 Uhr Wien. Das [Tagesarchiv](https://static.okx.com/cdn/okx/match/orderbook/pro/L2/400lv/daily/20261228/ALGO-USDT-SWAP-L2orderbook-400lv-2026-12-28.tar.gz) lieferte erneut HTTP 404. Kein Ersatz.

An den neun Messpunkten vergingen 1.001 bis 1.017 Millisekunden von der Logausgabe zum ausgewählten Buch. Ein Kontrakt entspricht zehn ALGO. Sichtbarer Briefwert am besten Preis zwischen 0,9929 und 350,8269 USDT, Median 32,6370 USDT. Die volle Referenzgröße von 1.000 USDT hätte an jedem dieser Messpunkte weitere Preisstufen benötigt. Weder Gesamtliquidität noch tatsächliche Ausführungszeit sind damit bestimmt. Keine neue Handelsepisode, keine frühere Renditesimulation. Dieselben Marktsignale können in beiden Laufzeiten vorkommen.

## ECO193 · Gemeinsame Risikogrenze

Acht synthetische Tests prüfen beide Zustellreihenfolgen, konkurrierende Schreiber, fehlerhaften Prüfwert, fehlende Nachrichten, Zeitgrenzen, weitere Kerzen und zweite Instrumente. Kontoübergreifend darf ein gleichgerichtetes ALGO-Ereignis je Kerze nur einmal reserviert werden. Im Test blockiert auch ein Gegenauftrag auf einem zweiten Instrument bei Überschreitung der Bruttogruppengrenze. Eine gemeldete Wiederholung mit identischer ID und gleichem Inhalt verändert den Zustand nicht. Weder eine Auswahlregel für konkurrierende Konten noch eine Priorität nach Ankunft ist freigegeben. Dauerhafte externe Verwahrung, geprüfte Uhren und Authentifizierung der Quellen bleiben offen.

## ECO194 · Wirtschaftliche Mindestanforderungen

21 V12-Paperkonten des ECO160-Auszugs, davon 17 mit Abschlüssen. Endstände am 28.12. zwischen 01.00 und 14.30 Uhr Wien. Unveränderte Buchungen in USDT. Als zusätzliche Belastungsrechnung werden Gebühren und positive Fundingbelastungen je abgeschlossener Buchung verdoppelt, Gutschriften bleiben unverändert. Kein Eingriff in M19.183 oder dessen vorab definierte Kostenregeln.

| Konto | Abschlüsse | Journal netto | Kostenstress |
|---|---:|---:|---:|
| ALGO 240 | 5 | +34,27 | +27,14 |
| ALGO 120 | 6 | +23,62 | +15,09 |
| ALGO 480 | 3 | +33,90 | +29,57 |
| ALGO 60 | 7 | +6,16 | −3,71 |
| Alle V12 einschließlich der vier oben | 76 | −642,09 | −738,24 |

Der positive Rest wäre höchstens der Spielraum für alle weiteren Kosten bis zum Nullergebnis im jeweiligen Auszug. Slippage außerhalb der Journalannahmen, Steuern, Infrastruktur, Daten, KI und eigener Aufwand sind nicht vollständig belegt. Keine Annualisierung, keine gemeinsame Portfoliorendite. Für eine wirtschaftliche Freigabe bleiben ein positiver Überschuss über die passive Vergleichsanlage nach Vollkosten, getrennte Zeiträume, Versuchskorrektur und unabhängige Prüfung erforderlich.

## ECO195 · Freigabematrix

| Entscheidung für Christoph | Empfehlung | Voraussetzung oder offene Prüfung |
|---|---|---|
| Bestehende Paperbots unverändert lassen? | Ja | Keine Umstellung aus Dezemberergebnissen |
| Empfang oder Risikobudget aktivieren? | Nein | Unabhängige Zeit-, Quellen- und Wiederanlaufprüfung fehlen |
| Kapital erhöhen? | Nein | Vollkosten, tatsächliche Ausführungen und statistischer Nachweis offen |
| 2027 freigeben? | Nein | M19.183 bleibt unverändert gesperrt. Versuchszahl und Mindestdauer ungeklärt. Nur Christoph kann gesondert freigeben |

Die 50 Quelldateien sind gegen den eingefrorenen Stand geprüft. Der 02.01., 15.02. und 16.06.2027 wären ausschließlich technische Prüftermine unter gesonderter Freigabe. Einziger vorgesehener Auswertungstermin 15.02.2028 um 18 Uhr Wien. Nichts terminiert. Claude und Copilot als externe Prüfer bleiben offen. Die getrennte Codex-Rechnung ersetzt deren Abnahme nicht.

## Reproduktion aus dem privaten Paket

Python 3.11+ mit Zeitzonendaten. Optional kann extract195.py aus den beiden ursprünglichen Meridian_OKX_L2_Dezember_Teil-Archiven anhand des alten Manifests die Segmente in einem neuen Ordner rekonstruieren. Dafür als Argumente Archivordner und leeren Zielordner übergeben. Die folgenden Prüfungen benötigen nur das ZIP.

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
