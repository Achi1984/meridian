# TS71–79 · Beobachtbare Ausführung und vorab geschätztes Risiko

[Festlegung #3303](https://github.com/Achi1984/meridian/issues/3303) · 31.12.2026 · Keine neuen Handelsregeln, keine Aktivierung oder Aufträge. Die historischen Daten wurden bereits untersucht.

## TS71–74 · Beobachtung

Öffentliche OKX-REST-Proben für lineare USDT-Swaps. [Schnittstelle](https://www.okx.com/docs-v5/en/), public/instruments und market/books. Die Vorprobe in preflight.json prüfte nur die Erreichbarkeit. Sie hat keine vollständige Zeitkette. probes.json enthält die erste dokumentierte Messung um 07:50:24 UTC. ALGO hatte bei 850 erforderlichen Kontrakten 3 am Ask und 532 am Bid. Bei WLD waren für 388 Kontrakte beide Seiten groß genug. Spreads 2,55 bzw. 3,89 Basispunkte.

Als zusätzliche Diagnose nach der ersten Messung folgte um 07:52:32 UTC eine eigene Aufnahme mit 20 Preisstufen (depth.json). Die beiden Zeitpunkte werden nicht vermischt. Umfang anhand des besten Preises auf ganze Lots abgerundet. ALGO 10 Basiseinheiten je Kontrakt, WLD 1. WLD hat hier eine andere Kontraktgröße als die synthetischen Testdaten von Copilot #3306.

| Seite | Kontrakte | Stufen | Mengengewichteter Preis | Nachteil ab bester Stufe in bp |
|---|---:|---:|---:|---:|
| ALGO Kauf | 850 | 4 | 0,11762134 | 1,81 |
| ALGO Verkauf | 850 | 5 | 0,11758045 | 0,81 |
| WLD Kauf | 389 | 1 | 0,2567 | 0 |
| WLD Verkauf | 389 | 1 | 0,2566 | 0 |

Nur statisch sichtbare Liquidität. Vergleichsgrößen 1.000 bzw. 100 USDT. Beide Richtungen separat, keine gemeinsame Order und keine Aussage über spätere Verfügbarkeit. Gebühren, Funding und Ausführungsverzug kommen hinzu. REST kann zwischenzeitliche Änderungen verpassen. Keine Probe stammt von einem echten Signal. Die 39 früheren Abschlüsse bleiben ohne Ausführungsbeleg.

### Offline und optionale Aufnahme

Python 3.12 mit pandas und numpy. Im Ordner python study.py und python -m unittest. Claude #3305 aus Lauf 52926320794 liegt separat unter ../ts71-claude, dort python -m unittest discover -s tests. Testdaten aus #3306 bleiben in dessen PR.

Für neue Einzelaufnahmen mit curl python capture.py bzw. python depth.py in eine neue Datei umleiten. python depth.py --stream nimmt nach Laden der Spezifikationen unabhängige Signalzeilen per stdin entgegen und gibt JSONL auf stdout aus. Beispiel für das Schema mit künstlichen Zeiten:

    {"id":"example","instrument":"ALGO-USDT-SWAP","side":"buy","model_ms":1,"observed_ms":2,"stake":1000}

Zeitstempel in UTC-Millisekunden. Keine privaten Daten einspeisen. Eine Abfrage je eingehendem Signal, serielle Verarbeitung, kein automatischer Start. Metadaten gelten für die Sitzung. Doppelte IDs innerhalb einer Sitzung und Lesefehler ergeben Lücken. Die Zeitprüfung verlangt Beobachtung ≤ Anfrage ≤ Börsenzeit ≤ Empfang. Höchstens 1 s Buchalter und 5 s bis Eingang ab Beobachtung als technische Qualitätsgrenzen. Keine Auswahl späterer besserer Quotes. Die Abweichung von Modellzeit zu Beobachtung wird separat ausgegeben. Kein lückenloser Tickstrom, keine Bestätigung der ersten handelbaren Quote. Für verifizierte Ergebnisse fehlen eine vollständige Signalquelle und Abrechnungen. Null verifizierte neue Trades bedeutet unbekannte Rendite.

## TS75–77 · RE134 gegen feste Drittel SPY, QQQ und GLD

Eingabe ../ts61/daily.csv.gz aus #3292. Je Zeitraum und Kosten-/Verzögerungsfall separat. Gewicht am Tag t aus den 252 vorangegangenen Tagesrenditen bis t−2, Stichprobenstreuung mal √252. Ziel 5 % geteilt durch diese Schätzung, auf 100 % begrenzt. Rest in Cash zu 0 %. Beginn ab Index 253. Kosten auf die tägliche Gewichtsänderung nach Drift zusätzlich zu enthaltenen Modellkosten, 10 bp bzw. 20 bp im Stress, einschließlich erster Anlage und abschließender Liquidation. CAGR mit Kalendertagen, Drawdown vom bisherigen Hoch einschließlich Startkapital. Ein Vorlauf pro Ära. Alle acht Paare in comparison.csv.

Vom 04.01.2021 bis 30.11.2026 bei Basiskosten und erster Eröffnung liegt RE134 mit 6,12 % pro Jahr über RE81 mit 4,78 %. Realisierte Volatilitäten 5,11 % und 5,26 %, maximale Rückgänge 6,03 % und 8,81 %. Bei doppelt angesetzten Zusatzkosten und den historischen Stressannahmen bleiben bei erster Eröffnung 5,72 % und 4,69 %. In allen acht verwandten Fällen war der Rückgang von RE134 kleiner und die Rendite höher. Die erreichten Risiken unterscheiden sich. Die ursprüngliche 12-%-Hürde bleibt verfehlt. Keine Validierung der historischen Eingangsdaten auf spätere Revisionen. Keine neue unabhängige Stichprobe. Claude bestätigt alle 16 Endwerte und Jahresrenditen.

## TS78–79 · Gemeinsame Kapazität

QF31 aus #3298, geschlossene Trades vom 12. bis 30.12.2026. Höchste Bruttobelegung original 2.100 USDT und mit kombinierter Begrenzung 1.000 USDT. In der Spitze kein freier Betrag. momentum.csv ist die unveränderte Datei research/ts151/ts41/ledger.csv aus #3260 bei 0530aeaad859ae3c219e273d9541d68688958142. Beide Momentum-Modelle sind Alternativen. Sie belegen jeweils 52 von 53 Wochen nominal 1.000 USDT bei 1.000 USDT Referenzkapital. BLZ blieb am 24.12.2024 in Cash, damit 750 brutto und 250 netto long. Der erste Validierungslauf erkannte diese Ausnahme und brach ab. Die Prüfung akzeptiert die dokumentierte Cash-Position bei unverändertem Dateihash. Keine zeitliche Überschneidung, daher gemeinsame Spitze und Ergebnis unbekannt.

capacity.py prüft hypothetische zusätzliche Anfragen bei vollständigem synchronem Bestand. Bruttonominale aller offenen und reservierten Positionen je Arm sind positiv anzugeben. Bestehende Belegung bleibt unangetastet, simultane Anfragen teilen nur den Rest proportional abgerundet auf Cent. Kein Gleichsetzen von Nominal, Margin und Verlustrisiko. Rein synthetischer Test ohne Anwendung auf laufende Konten. TS80 in #3307 zeigt den datierten Stand der ersten Probe und des historischen Risikovergleichs.
