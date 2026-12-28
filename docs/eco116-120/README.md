# ECO116–120 · 28.12.2026 · Keine Freigabe

Dezember ist ausschließlich Betriebsdiagnose. Keine neue Strategie oder Optimierung, keine Änderung an M19.183 oder der 2027-Sperre. Python 3.11+ mit Standardbibliothek im entpackten privaten Paket. GitHub enthält nur Code und Methodik.

    sha256sum --quiet -c pins120.txt
    (cd end120 && sha256sum --quiet -c SHA256SUMS && python -B -m unittest -q)
    python -B end120/replay.py | cmp - results120.json
    python -B end120/verify.py | cmp - check120.json

## ECO116 · Zeitbelege

Nur temporär getestetes SQLite-Journal. Markt und UTC-Barzeit identifizieren das Ereignis. Ein vollständiger synthetischer Verlauf enthält Kerzenschluss, Empfang, Signal, Entscheidung, Ankunft und Ausführung. Doppelte Meldungen mit identischem Inhalt sind wirkungslos. Konflikte, Lücken oder unzulässige Zeitfolgen führen zum Rollback. Intervalle mit Uhrunsicherheit können sich überlappen. Vollständigkeit ist keine Freigabe. Ein lokal berechneter Hash erkennt Rücksetzung nur bei unabhängig bewahrtem Sollwert. Keine Produktionsanbindung oder Authentisierung, keine Aufnahme realer Orders.

## ECO117 · Paarvergleich mit vorgegebenen Zeitpunkten

Vier abgeschlossene ALGO-240-Fälle und 18 abgeschlossene WLD-Basisfälle. Jeweils erstes vollständiges Level-2-Zeitniveau strikt nach Referenz plus 1.000 ms. Dies ist ein einheitlicher Prüfversatz aus ECO60, keine gemessene Netzwerklatenz. ALGO früh bedeutet Kontrollpunkt der Eingangsdaten, spät die Ausgabe der Papierbuchung. WLD früh bedeutet Beobachtung des Signals, spät den Datenabruf der Einstiegsbar. Nr. 5 hat zwei gleiche Referenzen. Bei einem Zeitstempel werden alle Meldungen bis zum nächsten unterschiedlichen Zeitstempel berücksichtigt.

ALGO nutzt die unveränderte Kontraktzahl aus ECO60, zehn Einheiten je Kontrakt und sieben Basispunkte. WLD nutzt für beide Zeitpunkte je Fall die abgerundete Modellmenge aus 100 / entry_fill, eine Einheit und acht Basispunkte. Die Menge ist rückblickend festgelegt. Eine Kursschwankung kann folglich den Zielbetrag überschreiten. Das ist keine Aussage über verfügbare Margin. Nominal und Nominal plus Gebühr stehen separat in results120.json. Buchpreise sind mengengewichtet. Bei Shorts wird der Nominalwert positiv ausgewiesen. Keine Prognose oder Ersetzung von Einstiegen, Stops, Ausstiegen oder Gewinnen. Die offenen Fälle vom 28.12. liegen außerhalb dieser Tagesarchive.

## ECO118 · Konten und Belege

ALGO v12-algo-240, GitHub-Commits 12b12a8dd6c7f0b38db6f2a8dd092dc88f13d215 und d2c458033d3ee39f59f08ff2106c9a8a8ab60149, Jobs 161626660980 und 161634150965. Die zwei Logzeilen sind gegen die Zustände geprüft. WLD aus paper-dashboard-data/wld-breakout-forward.json. Cubrik-Demo über 20 Tage mit dem Vorabruf abgeglichen. Separate Finanzierung für Gold sowie der gemeinsame V2–V5-Export von Northflank fehlen. Kein Zugriff auf produktive Server.

## ECO119 · Gegenprüfung

Zur erneuten Ableitung aus Tagesdateien die privaten Meridian_OKX_L2_Dezember_Teil1.zip und Teil2.zip aus dem bestehenden Bestand nach books120/Meridian legen. Die unabhängigen Ausgaben im Paket stammen von zwei Codex-Prüfern mit eigener Buchrekonstruktion. Die separate Claude- und Copilot-Abnahme ist offen. Keine gemeinsame Bestätigung der übrigen 15 WLD-Fälle.

    python -B end120/slices.py books120 rebuilt
    python -B independent120/recalc.py | cmp - independent120/results.txt
    python -B check120/wld.py | cmp - check120/results.txt

Für einen neuen Replay rebuilt in einer separaten Paketkopie als Quelle für die gz-Dateien und index.json unter raw120 verwenden. Gleicher Inhalt kann mit anderer gzip-Version abweichende Archivprüfsummen ergeben. Das Hauptprogramm prüft die rekonstruierten Werte gegen die Ausgaben beider Prüfer. Die Eingangszeiten und Größen sind gemeinsame Voraussetzungen. Lokale Prüfsummen belegen keine externe Herkunft.

## ECO120 · Entscheidung bis 31.12.2026, 18 Uhr Wien

2027 freigeben? Nein. M19.183 unverändert halten. Kapital oder neue Bots freigeben? Nein. Weiter prüfen? Ja, zunächst Originalbelege abgleichen. Für eine spätere separate Entscheidung fehlen synchronisierte Ausführungsquittungen, vollständige Kosten, unabhängige Quellenabnahme, Versuchszahl und hinreichende Teststärke. Kein automatischer Jahresstart.
