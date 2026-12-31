# QF31–39 · Gemeinsame Belegung bei ALGO und WLD

[Festlegung vor der Rechnung](https://github.com/Achi1984/meridian/issues/3293#issuecomment-8247723365) · [TS61 #3292](https://github.com/Achi1984/meridian/tree/ebcc356fabcc8023e0045d1e49bb78a7d7af654f/research/ts61) · 31.12.2026

39 abgeschlossene Modelltrades aus drei getrennten Konten. Offene WLD-Position nach dem letzten Abschluss separat, ohne Endwert. Kein Nachweis ausführbarer Kurse. Siehe ../ts61/README.md zu den verspäteten Einstiegen. Alle Zeitangaben im Modell, keine Veränderung der laufenden Konten.

## QF31–35 · Vergleich in USDT

| Szenario | Spitze brutto | Stunden über 1.000 | Netto | Stress | Größter Rückgang aus Abschlüssen | Summe Einstiegsnominal |
|---|---:|---:|---:|---:|---:|---:|
| Original | 2.100,00 | 24,75 | 116,62 | 86,72 | 43,39 | 19.200,00 |
| EWMA | 2.032,31 | 17,75 | 112,19 | 86,97 | 32,99 | 16.846,31 |
| Grenze | 1.000,00 | 0 | 63,09 | 45,93 | 23,56 | 10.300,00 |
| Grenze und EWMA | 1.000,00 | 0 | 61,70 | 46,99 | 18,78 | 9.464,92 |

Die EWMA-Varianz je Strategie beginnt bei 0,01² und wird je bekanntem Abschluss mit 0,94 × alter Varianz + 0,06 × (Netto / ursprüngliches Nominal)² aktualisiert. Faktor min(1, 0,01 / Wurzel der Varianz). Nur vor dem Einstieg gemeldete Abschlüsse. Volatilität pro Trade, keine Tagesvolatilität. Die Konten haben unterschiedliche Haltedauern. Auch bei entfallenem Trade bleibt die ursprüngliche Modellreihe die Informationsquelle.

ALGO 120/240 je 1.000 USDT, WLD 100. Beide ALGO-Arme überlappen 17,25 Stunden, alle drei 7,5. Brutto ohne Richtungsverrechnung. Modellierte Freigabe am Ausstieg, WLD am Ende der 30-Minuten-Kerze. Meldungen treffen später ein. Zeitgleiche neue Anfragen teilen sich den Rest proportional. Kein späteres Auffüllen. Beide begrenzten Varianten lassen einen WLD-Einstieg aus. Erste technische Rechnung zählte eine Gleitkomma-Restgröße von rund 1e−13 USDT als Position. Rest unter 1e−8 auf null gesetzt, Nullpositionen aus den Abschlussreihen entfernt und erneut geprüft.

Netto und ausgewiesene Kosten linear skaliert. Stress zieht Gebühren, explizite Slippage und positive Fundingzahlungen ein weiteres Mal ab. Nicht ausgewiesene Slippage ist im Stress nicht ergänzt. Die verringerten Rückgänge gehen mit niedrigerem Umsatz einher. Keine Aussage über maximalen Verlust, Intratrade-Risiko, Margin, Korrelation außerhalb dieser Stichprobe oder realisierte Ausführung. 1.000 USDT sind eine Modellannahme zum Vergleich.

## QF36–39 · Diagnose am Ende jeder ursprünglichen Reihe

| Arm | Abschlüsse | Netto | EWMA-Netto | Längste Verlustserie | Rückkehr zum letzten Hoch |
|---|---:|---:|---:|---:|---|
| ALGO 120 | 9 | 68,42 | 66,15 | 2 | erreicht |
| ALGO 240 | 8 | 41,70 | 42,48 | 3 | offen seit 88,75 Stunden |
| WLD | 22 | 6,50 | 3,56 | 4 | offen seit 198 Stunden |

Erholung ab erstem Abschluss unter dem bisherigen Hoch bis zum Wiedererreichen, offene Dauer bis zum jeweils letzten Abschluss. Gleichzeitige Abschlüsse aggregiert. Kein automatischer Neustart. WLD zuletzt −1,44 gegenüber +0,99 USDT je Abschluss in der vorherigen Fünfergruppe. Hinweis auf Verschlechterung, kein Signifikanztest. ALGO hat jeweils weniger als zehn Abschlüsse. Keine automatische Sperre oder Umschichtung.

Aus research/qf31 mit Python 3.11+ und Standardbibliothek ausführen.

    python -B -m unittest
    python -B budget.py > /tmp/qf31.json
    cmp report.json /tmp/qf31.json

allocation.csv enthält je Trade Start, Ende und Kenntniszeit in Unix-Millisekunden sowie die vier Nominale. report.json enthält alle Ergebnisse einschließlich Stress, Warnhistorie und unvollständiger Erholungen. Eingabedateien aus dem Basiszweig werden per SHA-256 geprüft. QF40 in [#3297](https://github.com/Achi1984/meridian/pull/3297).
