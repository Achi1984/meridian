# Meridian · ECO131–135 · 28.12.2026

Keine Aktivierung, keine produktive Risikogrenze und keine Handelsfreigabe. Dezember ist Betriebsdiagnose. M19.183 und die 2027-Sperre bleiben unverändert.

## Reproduktion

Python 3.11+ mit Standardbibliothek und Zeitzonendaten. Im entpackten privaten Paket ausführen. GitHub enthält nur Code und Methodik.

    sha256sum --quiet -c pins135.txt
    (cd end135 && sha256sum --quiet -c SHA256SUMS && python -B -m unittest -q)
    python -B independent135/exposure.py | cmp - independent135/results.json
    python -B end135/audit.py | cmp - summary135.json
    python -B end135/audit.py --csv | cmp - Konten135.csv
    python -B end135/extra.py | cmp - extra135.json
    python -B end135/research.py | cmp - sources135.json

## ECO131 und ECO132

ALGO 240 bleibt zum Kontrollstand 11:45 Wien offen. Der Modellzeitpunkt 14:15 ist weder Abschluss- noch Kursbeleg. Kein Hintergrundlauf. Das letzte Einzelupdate ist separat von der vorherigen Kontentabelle abgelegt. Datenstände je Zeile in Millisekunden UTC. Die vier MR-Auszüge enthalten keine Kalender oder künftigen Termine. Original-Blob-IDs in raw135/refs.json dienen der Zuordnung vor Datenreduktion.

V12 überschneidet sich bei gleichem Coin und gleicher Einstiegszeit. Die Sicht verwendet Einstiegsnominal, nicht Margin. Für die Spitze enden Intervalle exklusiv. Ein zweiter Codex-Prüfer hat mit eigenem Code ab Journalen gegengerechnet. Die Abstimmung erfasst keine gemeinsame Kontoverfügbarkeit, tatsächliche Ausführbarkeit oder Diversifikation. Separate Prüfung von WLD und Cubrik in extra135.json. V2 bis V5 fehlen weiterhin als aktueller gemeinsamer Export.

## ECO133 · Offline-Budget

Nur synthetische Reservierungen in einer isolierten temporären SQLite-Datenbank. Alle Größen sind positive ganze Einheiten derselben Rechenwährung. Bruttolimit einschließlich Gebührenreserve, Instrument- und Gruppenlimit vor Gebühren sowie Verlustbudget einschließlich Gebühren. Keine Verrechnung gegenläufiger Positionen. Gleiche Kombination aus Instrument, Zeit und Richtung darf kontenübergreifend nur einmal reserviert werden. Unbekannte Zuordnungen oder fehlende Risikowerte sperren den Antrag. Pending und offene Positionen belegen dieselben Limits. Wiederholung desselben Tokens erzeugt keine neue Reservierung. Bei identischem Signal bleibt die Sperre auch nach Schließung bestehen.

Die Werte in test135.py sind Testwerte. Der parallele Test prüft fünf verschiedene Ereignisse gegen das Instrumentlimit. Der zweite Test spielt die fünf gleichen ALGO-Einstiege mit künstlichen Beträgen ein. Die Reihenfolge ist kein Auswahlverfahren. Erste Reservierung gewinnt nur im Test. Kein Produktionsanschluss, keine autorisierte Positionsschließung, keine Teilfüllungslogik, kein belastbarer Schutz gegen veraltete Zustände oder Ausfall der Datenbank. Vor einem Einsatz fehlen insbesondere kalibrierte Verlustgrenzen, Abgleich offener Orders, autorisierte Freigabe und unabhängige Abnahme.

## ECO134 und ECO135

Konten135.csv sortiert nach realisiertem Modellnetto in Prozent des jeweiligen Startbetrags. Keine Annualisierung. Unterschiedliche Startzeiten, offene Positionen und Mehrfachzählungen verhindern eine Portfoliorendite. Null Abschlüsse geben keine Evidenz. Spalten closed_cost und closed_funding enthalten nur abgeschlossene Geschäfte. Positives Funding ist Aufwand, negatives eine Gutschrift. Maker mit 2 bp Einstieg, sonst 7 bp, alle Ausstiege 7 bp. Gebührenmodell und Journalbuchungen sind keine echten Abrechnungen. marked enthält offene Positionen, without_best entfernt den besten Abschluss. notional_hours misst das zeitgewichtete Einstiegsnominal einschließlich offener Positionen bis zum jeweiligen Kontostand. Es fehlen Vollkosten für Steuern, Zeit und Infrastruktur. Keine Kapitalfreigabe.
