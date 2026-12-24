# M14.06–10 · Paperdiagnose

Vorabplan #2408, unabhängige Kontrollrechnung #2409. Ausschließlich Offlineanalyse. Keine Freigabe und kein Datensatz ab 2027. Die aggregierte Rangfolge war bereits bekannt. Kleine, korrelierte Stichproben erlauben keine Aussage zur statistischen Signifikanz.

Aus scripts/m1410 je einmal python -m unittest discover und python -m unittest discover -s independent1410 ausführen. python audit.py SNAPSHOTS erwartet pro Konto ein Verzeichnis (v12-Präfix entfernen) mit revision (Commit-ID), state.json und events/*.json aus derselben Revision. Nur vorab auf 2026 oder früher beschränkte Snapshots bereitstellen. Erwartet algo-{paper,120,240,480}, icp-{paper,120,240,480}, {ena,etc,ltc}-{240,480} und maker108. JSON nur privat speichern.

- 06/07 Long-Zeitausstiege. Kursbeitrag minus modellierte Gebühren minus signiertes Funding. Separater offener Liquidationswert nach modellierten Schließkosten. Maker-Zeit ab Signal, sonst ab Einstieg. Ohne besten Gewinn und doppelte modellierte Gebühren jeweils nur auf Abschlüsse. Ohne besten Gewinn ist eine arithmetische Sensitivität ohne Neusimulation.
- 08 Nur gleiche Einstiegsmillisekunde im selben Markt. Lineare Umrechnung auf 1.000 USDT je Einstieg. Ein Signal kann in mehreren Konten vorkommen. Unterschiedliche Märkte und Tage getrennt beurteilen.
- 09 collect.py ruft einmalig vier öffentliche Spotbücher ab. Keine Weitergabe an Bots und keine Ausführungssimulation für Perpetuals. Status ok gilt nur zum Empfangszeitpunkt.
- 10 delta zeigt die Differenz bestehender paralleler Ausstiege zum gebuchten Ausstieg. Keine nachträgliche Auswahl des besten Ausstiegs pro Trade. Ungefüllte Orders ohne gesicherte Ausführung bleiben unbewertet. Keine echten Börsenabrechnungen oder separaten Slippage-Messungen.
