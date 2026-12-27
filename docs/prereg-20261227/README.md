# Meridian · Register und Prüfentwurf · 27.12.2026

Isolierte Dokumentation für #3030 und #3031. Keine Aktivierung. Entwicklungsschluss 30.11.2026. Nur vorhandene Nachweise, keine neuen Strategieauswertungen.

1. catalog.csv enthält Fingerabdrücke für 3.024 erreichbare Vorgänge bis #3029. Die Nummern 668, 1007, 1056, 1058 und 1060 waren nicht abrufbar. Ein fehlender Vorgang ist kein belegter Fehlversuch. v12.csv erfasst weitere Titelverweise separat.
2. MAPPING.md erklärt map.csv. unresolved.csv enthält die 38 offenen Hauptzuordnungen. Eine Zuordnung ist kein Nachweis einer Vorabregistrierung.
3. EVIDENCE.md dokumentiert 1.952 Quellenzeilen und ihre Grenzen. Für K fehlen insbesondere vollständige Konfigurationslisten und die belegte Abgrenzung von Wiederholungen. Keine pauschale Gleichsetzung von Zeilen und Versuchen.
4. ARCHIVE.md dokumentiert den privaten Bestand und seine Prüfung. Die Daten bleiben außerhalb des Repositories.
5. STATISTIK.md ist der verbindlich gemeinte Vorschlag zur Entscheidung durch Christoph. Der Messstart bleibt gesperrt. sample_sizes.csv enthält ausschließlich theoretische Planungswerte.

Prüfung im Verzeichnis mit sha256sum -c SHA256SUMS und python -m unittest discover -p '*test*.py'. Vorheriger Registerstand im Verzeichnis docs/verification-20261227. Vollständige unabhängige fachliche Abnahme offen.
