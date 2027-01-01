# JB18 | Rekonstruktion der OKX-Orderbücher für ALGO
Nur Betriebsdiagnose Dezember 2026. Entwicklungsschluss 30.11.2026. Der Test berechnet bestehende Buchungen nach, ohne neue Parameter, Signale oder Aufträge.

| Minuten | Fälle | Paper netto | L2 netto | L2-Kosten inkl. Funding | Kaufstufen | Verkaufsstufen |
|---|---:|---:|---:|---:|---:|---:|
| 120 | 5 von 6 | +11,80 | +62,42 | 10,86 | 1–7 | 4–9 |
| 240 | 4 von 5 | +46,21 | +73,60 | 8,16 | 3–9 | 1–5 |

Summen in USDT nur für die abgedeckten Zeitpaare. Vier Modellstarts sind beiden Gruppen gemeinsam, insgesamt fünf verschiedene abgedeckte Starts. Die beiden fehlenden Fälle betreffen denselben Start am 28.12. Keine Hochrechnung. In 16 von 18 simulierten Käufen und Verkäufen reicht die beste Preisstufe allein nicht. Sichtbare kumulierte Mengen decken alle 18 Seiten zum jeweiligen Modellzeitpunkt. Vollständige Reproduktion der Kontraktzahlen, Kauf- und Verkaufssummen, Anzahl der Preisstufen, Ausführungskosten und Nettoergebnisse im Archiv.

Bei den neun abgedeckten Fällen lagen zwischen modelliertem Einstieg und protokolliertem Ergebnis 1.468.400 bis 1.764.055 ms. Der Replay greift auf den ersten vollständigen Buchstand strikt nach dem jeweiligen Ergebnis plus einer Sekunde zu. Einstieg 1.001 bis 1.313 ms nach Ergebnis, Ausstieg 1.005 bis 1.335 ms. Kontraktzahl aus dem Buch zum oder vor dem Ergebnis, maximal 1.000 USDT inkl. angenommener 7 Basispunkte je Seite beim Kauf, zehn ALGO je Kontrakt. Gebühren, beide halben Spannen, Kosten der weiteren Preisstufen und Funding sind im Netto bereits berücksichtigt.

Die Papierbuchungen und die späteren Buchstände beruhen auf verschiedenen Zeitpunkten. Ihre Differenz ist keine reine Slippage. Für alle 22 Ergebnisereignisse fehlt ein belegter Signalempfang. Eine bessere spätere Rechnung bestätigt weder das ursprüngliche Preisniveau noch reale Fills. Stornos, gemeinsame Liquidität, Teilausführungen und Konkurrenz sind ungeklärt. Keine Freigabe.

Reproduktion mit Python 3.11+ aus diesem Ordner über python recheck.py /Pfad/Meridian_ECO196-200.zip. Der Archiv-Hash ist im Code hinterlegt. Das private Archiv bleibt separat. Das Skript liest nur Datendateien, kontrolliert die Hashes der L2-Ausschnitte, ordnet Updates den beiden Seiten zu und schreibt audit.csv neu. Zeitangaben UTC in Millisekunden. entry_gap_ms und exit_gap_ms messen die Differenz zwischen Modell- und Ergebniszeit, entry_wait und exit_wait die Differenz zwischen Ergebnis und verwendetem Buchstand.
