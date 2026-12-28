# ECO121–125 · Betriebsprüfung vom 28.12.2026

Keine Freigabe. Dezember dient ausschließlich der Prüfung bereits dokumentierter Paperfälle. Entwicklungsstichtag 30.11.2026. Keine Varianten, Aktivierung, Orders oder Änderung an M19.183 und der Sperre 2027.

## Wiederholung

Im entpackten privaten Paket unter Python 3.11+ mit Standardbibliothek im Hauptverzeichnis ausführen. GitHub enthält nur die Skripte und diese Beschreibung.

    sha256sum --quiet -c pins125.txt
    (cd end125 && sha256sum --quiet -c SHA256SUMS && python -B -m unittest -q)
    python -B end125/ledger.py | cmp - ledger125.json
    python -B end125/decision.py | cmp - decision125.json

Die separat gesicherten Meridian_OKX_L2_Dezember_Teil1.zip und Teil2.zip sind für die erneute unabhängige Ableitung aus den vollständigen Tagesarchiven erforderlich. Beide in books120/Meridian legen.

    python -B independent125/wld.py | cmp - independent125/result.json
    python -B reviewer125/verify_exit.py | cmp - reviewer125/result.json
    python -B end125/exit_slices.py books120 rebuilt

Die markierten Ausstiegssegmente liegen bereits unter raw125. Neu erzeugte gz-Dateien und index.json können dort in einer Paketkopie zum Nachrechnen eingesetzt werden. Kompression kann versionsabhängig abweichen. Die frühen und späten Einstiegswerte aus results120.json stammen aus ECO120. Die dortigen drei WLD-Sonderfälle und vier ALGO-Fälle wurden im Vorgängerpaket separat geprüft. Interne Prüfsummen sichern den Transport, keine externe Beglaubigung.

## ECO121 · ALGO 240

Die 97 vollständig abgeschlossenen 15-Minuten-Kerzen und die zugehörigen Raten reproduzieren das Signal und den gespeicherten Fingerabdruck des Kontrollpunkts. Vergleichscode in proof/algo.txt, abgeglichen mit scripts/reversal240/paper.py, Blob 7a0075f71373109b250f095cb9e9c1378249764f. Die vorherige und die folgende Papierbuchung stammen aus GitHub-Jobs 161626660980 und 161634150965. Die Ausgabezeit des vorherigen Laufs ist eine obere Grenze für das Vorliegen der Eingangsdaten. Die Signalberechnung zu genau diesem Zeitpunkt ist unbewiesen.

- https://www.okx.com/api/v5/market/history-candles?instId=ALGO-USDT-SWAP&bar=15m&after=1798449300000&limit=97
- https://www.okx.com/api/v5/public/funding-rate-history?instId=ALGO-USDT-SWAP&limit=5&after=1798449300000
- https://www.okx.com/api/v5/market/history-trades?instId=ALGO-USDT-SWAP&type=2&after=1798449311000&limit=100

Für die zwei weiteren Umsatzabrufe gilt after gleich Referenz in Millisekunden plus 11000. Erster gemeldeter Kauf ab Referenz, kein handelbarer Ask. Kontraktgröße laut l235/ALGO-spec.json. Keine nachträgliche Anpassung. Der Dezember-28-Fall ist offen und nicht Bestandteil der abgeschlossenen Vergleichspaare.

## ECO122 und ECO123 · Ausführungsdiagnose

Alle 22 früher geschlossenen Fälle verwenden die späte ECO120-Referenz und unveränderte ganze Kontraktzahlen. ALGO zum Logzeitpunkt, WLD zur Datenabholung der jeweiligen Kerze. Jeweils erstes vollständiges Buch strikt nach Referenz plus einer Sekunde. Dies ist eine feste technische Annahme. Der späte Ausstieg bildet keinen zwingend ausführbaren Stopp ab. Gebühren je Seite 7 bzw. 8 bp. Die Buchkurse enthalten den sichtbaren Spread und die beanspruchte Tiefe. Keine weitere pauschale Slippage. Realisierte OKX-Fundingrate mal offene Stückzahl und Eröffnung der bestätigten Markpreisminute. Abrechnung im Intervall (Einstieg, Ausstieg], auf dem im Archiv vorliegenden Achtstundenraster. Positive Beträge sind Aufwand, negative Gutschriften. Kein Originalkontoauszug.

ledger125.json enthält jeden Fall. diagnostic bleibt eine Rechengröße, auch wenn Einsatz oder Stopplage den Einstieg ausschließen. Bei identischen Buchzeiten entfällt die Rechnung. net ist zusätzlich leer bei Nominalüberschreitung, Überschreitung inklusive Einstiegsgebühr oder einem Buchpreis jenseits der Modellstoppschwelle. Die rückblickende Auswahl ist kein handelbares Portfolio. Kein Überschreiben des Paperergebnisses und keine Nullsetzung fehlender Fälle. Zwei getrennte Codex-Prüfer rekonstruierten die übrigen 30 WLD-Einstiegswerte und alle 22 Ausstiegswerte. Das ist keine unabhängige Abnahme der gesamten Nettorechnung.

## ECO124 und ECO125 · Entscheidung

decision125.json trennt die ausgewiesenen Teilbeträge vom unbekannten Gesamtergebnis. Nominalstunden sind Einstiegsnominal mal Haltedauer, kein nachgewiesener Marginbedarf. Bei Gold sind Hebel und Teilverkäufe berücksichtigt. Finanzierung und tatsächliche Margin bleiben offen. Die Gold-Sensitivität zieht je 14 bp vom Ein- und Ausstiegsumsatz ab. Keine Rangfolge über Währungen. Für V2–V5 fehlen aktuelle Northflank-Exporte. Keine Aussage über den aktuellen Zustand aller Konten.

Empfehlung bis 31.12.2026 um 18 Uhr Wien. Keine Erweiterung und kein Kapital. 2027 gesperrt lassen. Vorrang haben ein unabhängiger Nachweis von zeitgerechtem Signalempfang, Menge und Ausführung sowie die Abnahme der Kostenrechnung. Keine produktive Instrumentierung ohne gesonderte Entscheidung.
