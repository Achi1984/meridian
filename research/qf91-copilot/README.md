# QF94–95 · Synthetische Gegenprüfung

Unabhängige Offline-Referenz für #3372; keine Konten, Netzwerke, Orders oder
Strategieberechnungen. Ausführen mit
`cd research/qf91-copilot && python3 -B -m unittest -v`.

Die Tests verwenden erfundene QF81-Minuten und separat erfundene
Veröffentlichungen. Die Referenz liest nur die für diesen Abgleich benötigten
QF81-Felder. Veröffentlichungen werden ausdrücklich als bereits normalisierte
Ereignisse (`arm`, `seen`, `events`) übergeben; ein echter QF91-Journaladapter
oder Vergleich mit produktiven Daten ist hier nicht vorhanden.

Identität ist Arm, Aktion, Modell-Kerzenbeginn und Richtung. Bei überlappenden
Minuten gilt der früheste Satz nach `(start, source)`, einschließlich Fehlern.
Ein dadurch verdrängter späterer Lauf zählt auch bei einem Gap nicht als
Modellbeobachtung; die Zeitangaben beziehen sich nur auf ausgewählte Sätze.
Wiederholte Ereignisse über Minuten oder Publikationen zählen einmal; mehrere
gleiche Identitäten innerhalb eines Satzes sind nicht unterscheidbar und werden
abgelehnt. Einstieg und Ausstieg sowie Richtungswechsel innerhalb einer Kerze
bleiben getrennt. Das erste Modell-Empfangsdatum und das erste
Publikations-Empfangsdatum werden unverändert ausgewiesen. Eine frühere
Publikation ist `publication_first`, kein rückdatierter Modelltreffer. Fehlende
Gegenstücke bleiben `model_only` beziehungsweise `publication_only`.

`compatible` bedeutet ausschließlich gleiche Ereignisidentität und spätere
oder gleichzeitige Publikationsbeobachtung, keinen Nachweis eines Fills oder
einer eindeutigen Intrabar-Zeit. Vorläufige Modellereignisse können sich ändern;
die Referenz speichert das Flag der ersten Beobachtung und bestätigt keine
endgültige Modellhistorie. Preise, Gebühren, Funding, PnL und QF71-Zulassung
werden weder geprüft noch abgeleitet.

Ein späterer Journaladapter muss insbesondere ALGO-Ausstiege anhand von
`exit_time` statt des dort enthaltenen Einstiegsfelds `at` normalisieren.
