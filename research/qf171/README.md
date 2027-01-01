# QF171–180 · Früher oder zum Journalzeitpunkt schließen?

Vorab #3432. Ein einziges auswertbares Paar, kein Nachweis eines wirtschaftlichen Vorteils. Rein lesend, ohne Orders, reale Ausführungen oder Wiederanlage.

## Auswertung

Das zusammenhängende Fenster beginnt mit der ersten verfügbaren Modellminute am 31.12.2026 um 12:30 UTC und endet am 01.01.2027 um 02:00 UTC exklusiv. 27 Archive und drei fixierte Journale. Die Phasenzuordnung folgt der Warnkerze. Schon vor dem Fenster ausgelöste Warnungen sind unbekannt.

* Technischer Abschnitt bis Mitternacht UTC. Bei WLD Long mit 131 Kontrakten fehlen beide Bücher. Beim WLD-Short mit 141 Kontrakten deckte die jeweils beste Verkaufsorder die gesamte Rückkaufmenge. Keine weiteren Preisstufen erforderlich. Pro Arm fehlt eine Modellminute.
* Vorwärtsabschnitt ab Mitternacht UTC. Keine erste Warnung. ALGO 120/240 fehlen je sieben Minuten und WLD sechs. In beiden Abschnitten bleibt die Portfoliodifferenz offen.

| WLD Short, 31.12. UTC | Frühe Warnung | Journal |
|---|---:|---:|
| Bekannt um | 15:36:08,218 | 16:16:37,348 |
| Buchantwort nach ms | 646 | 815 |
| Kontrakte am besten Ask | 34.000 | 33.869 |
| VWAP in USDT | 0,2254 | 0,2241 |
| Ausstiegsgebühr in USDT | 0,02542512 | 0,02527848 |
| Modellgewinn inkl. Einstieg vor Funding in USDT | 2,38348333 | 2,56692997 |

Der frühere Ausstieg hätte 0,18344664 USDT Gewinn gekostet. Die Tiefe des Momentbilds sagt nichts über eine spätere tatsächliche Füllung aus. Reale Slippage bleibt unbekannt.

## Festgelegte Regeln

QF171–174 übernehmen QF131 mit identischen Reservierungen, erster vorläufiger Warnung je Position, Wiederholungssperre und striktem Journalfenster. QF121 rundet auf ganze Kontrakte ab. Kein Ausweichen auf spätere Bücher oder andere Horizonte. Geteilte Bücher bleiben gesperrt.

QF175–177 prüfen die volle Größe an beiden Endpunkten erneut. Long verkauft in die Gebote, Short kauft aus den Angeboten. Buchwirkung ist die nachteilige Differenz zwischen VWAP und bestem Preis derselben Seite, multipliziert mit der Menge oder relativ zum besten Preis in Basispunkten. Sie steckt bereits im VWAP. Die QF111-Gebühr fällt je Ausführung einmal an. Beträge vor Funding.

QF178–180 teilen den Nettounterschied früh minus spät am Nullpunkt in geretteten Gewinn, entgangenen Gewinn, vermiedenen und zusätzlichen Verlust auf. paired_only fasst nur verfügbare Paare zusammen. Die Vollständigkeitsprüfung von QF131 bestimmt portfolio_delta. Fehlend ist kein Nullergebnis.

## Reproduktion

Im vollständigen Checkout ab #3429 unter research/qf171 mit Python 3.11 oder neuer ausführen.

    python3 -B -m unittest
    python3 -B journal171.py manifest.json > journal.json
    python3 -B execution.py journal.json ARCHIVE manifest.json > result.json
    diff snapshot.json result.json

Nur journal171.py braucht für den lesenden Abruf der fixierten öffentlichen Journale GitHub-Zugriff über QF91. ARCHIVE enthält die ZIP-Dateien aus manifest.json. Die mittlere Zahl im Dateinamen ist die GitHub-Run-ID. Nur geplante Erstläufe auf main. Die lokalen SHA-256-Werte werden geprüft. Die Archivaufbewahrung ist begrenzt. Keine Änderung an Bots, Handelsregeln, M19.183 oder Zeitplänen.
