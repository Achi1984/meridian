# ECO111–115 · 28.12.2026 · Prüfstand ohne Aktivierung

Die GitHub-Dateien gehören im privaten Paket nach end115/. Python 3.11 oder neuer mit Standardbibliothek. Vom entpackten Hauptordner aus prüfen.

    sha256sum --quiet -c pins115.txt
    (cd end115 && sha256sum --quiet -c SHA256SUMS && python -B -m unittest -q)
    python -B end115/audit.py | cmp - results115.json
    python -B end115/minimum.py | cmp - Mindestanforderungen.csv

## ECO111 · Abdeckung

Die 25 Branches aus raw105/report.json wurden einzeln über state.json abgefragt. Für 21 vollständige Dateien Git-Blob-ID nachgerechnet. Bei den vier MR-Dateien vor Reduktion abgeglichen, anschließend Kalender und nicht benötigte Felder entfernt. Die Git-IDs bezeichnen die Originale. Kontostände mit unterschiedlichen Zeitpunkten sind keine gleichzeitige Portfoliobewertung. Zwei übereinstimmende Zeitstände der Phasenbots beweisen keinen Ausfall. V2 bis V5 fehlen als aktuelle gemeinsame Northflank-Exporte weiterhin. Keine fehlenden Werte als Gewinn oder Verlust einsetzen.

## ECO112 · Zeitgerechte Signale

ALGO verknüpft vier archivierte 97-Kerzen-Kontrollpunkte anhand von Job, Fenster und Prüfsumme mit den Einträgen aus ECO52. proof/algo.txt verarbeitet abgeschlossene 15-Minuten-Kerzen und setzt den modellierten Einstieg auf den Eröffnungskurs. Ein vollständiges Bar-Update steht im dokumentierten Ablauf erst nach dem Schluss und der Wartezeit von 90 Sekunden zur Verfügung. Ein früherer Kontrollpunkt kann genügend Eingangsdaten für die Regel enthalten. Er ist kein Quittungsbeleg einer Signalberechnung oder Ausführung.

WLD verknüpft den Abruf von paper-dashboard-data/wld-breakout-forward.json mit ECO40. Die Datei raw115/wld_source.txt ist der zum Abrufzeitpunkt verfügbare Stand von scripts/research/wld_breakout_forward.py auf main, kein Nachweis jedes historischen Deploymentstands. Zeilen 61, 80–88 und 103 setzen den Abrufzeitpunkt für den verarbeiteten Stapel. Das Catch-up-Merkmal der Einstiegsbar erfordert zwei Intervalle seit deren Beginn. Es bescheinigt keinen rechtzeitigen Signaleingang. Die Stoppzeiten beziehen sich auf Modellschwellen und Umsatzdaten, nicht auf ausführbare Preise.

OfflineCapture nimmt nur zugeführte Testereignisse entgegen. Je Schlüssel aus Markt und Barzeit sind sechs Zeitbelege nötig. Abschluss der Kerze, Dateneingang, Signal, Entscheidung, Ankunft und Ausführung. UTC-Millisekunden mit expliziter Uhrunsicherheit und Ordnungsnummer. Überlappungen bleiben unsicher. Ein identisches Duplikat wird ignoriert, ein Konflikt abgewiesen. Keine Uhr, kein Netzwerk, kein dauerhafter Speicher, keine Schnittstelle zu Orders. Eine zeitliche Übereinstimmung allein belegt weder Preis, Menge, Echtheit noch Ausführbarkeit. Kein Ersetzen fehlender Zeiten durch Schätzungen. Der Prüfer ist nur für Betriebsbelege 2026 und synthetische Beispiele vorgesehen.

## ECO113 und ECO114 · Kosten

Cubrik-Demo über 20 Tage mit dem ausgewiesenen Saldo auf Basis 100.000 USD abgeglichen. Der Saldo identifiziert keine separat gebuchten Finanzierungskosten. Weder Nullkosten noch reale Gebühren daraus ableiten. Die Gold-Sensitivität belastet beide Umsätze mit 14 bp. Gold-Einheiten gemäß Symbol, Demo-Saldo laut Plattform in USD. Fremdwährungsumrechnung separat offen.

Die CSV enthält 25 zentrale Konten, eine WLD-Basis, zwei Goldinstrumente und vier fehlende Einzelkonten. ECO105 liefert die abgeschlossenen Buchungen für den Gebührenstress und den separaten Abzug der drei besten Abschlüsse. Anzahl und Netto werden gegen die neuen Belege geprüft. Einfache Finanzierung bleibt im Gebührenstress unverändert. Spalten 7 und 8 zeigen einen angenommenen Jahresaufwand von 60 bzw. 660 USD, jeweils vollständig einem einzelnen Konto zugerechnet, bei rechnerischer USD/USDT-Parität. Keine Addition gemeinsamer Kosten über Konten. Keine annualisierten Papergewinne. Leere Felder sind unbekannt oder nicht anwendbar.

Mindestanforderungen für einen Ausbau sind dokumentierte rechtzeitige Preis- und Mengenbelege, positiver Überschuss über den vorab bestimmten passiven Vergleich nach Vollkosten und bei doppelten Handelskosten, getrennt positive Zeiträume, Robustheit ohne die drei besten Abschlüsse und unabhängige Reproduktion. Steuern, KI, Daten und Zeitbudget explizit erfassen. Vollständige Versuchskorrektur und bestehende strengere Hürden bleiben bindend. Die CSV ist ein zusätzlicher Ausschlussfilter und erteilt keine Freigabe.

## ECO115 · Entscheidung für Christoph bis 31.12.2026 um 18 Uhr Wien

- 2027 freigeben? Nein. M19.183 unverändert lassen. Keine Datenerfassung starten, keine Zwischenauswertung, kein Nachholen. Die Sperrdatei wird gegen ihren festgelegten Hash geprüft.
- Neue Bots, Kapital oder Eingriffe in die bestehenden Reporter freigeben? Nein.
- Unabhängige Prüfung vorhandener Originalbelege weiterführen? Ja. Priorität haben Rohzeitstempel, Preis und Menge von ALGO und WLD, danach der V2–V5-Export und die Gold-Finanzierungsbuchungen. Externe Abnahme und unabhängige Produktionsnachweise bleiben offen.
