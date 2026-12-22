# Bauaufträge an Claude

Ein Issue mit dem Titel `[CLAUDE] …`, erstellt über das Konto Achi1984, startet Claude automatisch. Für einen neuen Versuch oder eine Nachbesserung im selben Issue mit `@claude AUFTRAG` kommentieren. Jeder Lauf beginnt auf dem aktuellen `main` und erzeugt einen neuen Entwurfs-PR.

## Vorlage

```
Titel: [CLAUDE] Kurzer Auftrag

Ziel: ein konkretes Ergebnis
Dateien: was geändert werden darf
Nicht anfassen: laufende Konten, Workflows, …
Fertig, wenn: prüfbare Bedingung und Testbefehl
Hintergrund: Links zu Issue, PR oder Bericht
```

## Was Claude darf

- Code, Tests und Dokumentation auf einem eigenen Branch ändern und Tests ausführen.
- Einen Entwurfs-PR öffnen. Gemergt wird von einem Menschen oder dem Lead.

## Was dieser Weg nicht kann

- `.github/`, `.claude/`, `AGENTS.md`, `CLAUDE.md`, `MERIDIAN_*` und die eigene Prüfung ändern. Solche Änderungen verwirft der Lauf vollständig.
- cubrik, Börsen, Northflank oder geplante Aufgaben erreichen. Dafür gilt `[CLAUDE-CHAT]`, Umsetzung nur mit Christophs Freigabe im Chat.
- Mergen, Agents starten, Orders senden oder Geld ausgeben.

## Hinweise

- Das Repo ist öffentlich. Issues und Kommentare anderer Konten starten nichts und werden Claude nicht vorgelegt.
- Der PR stammt von GitHub Actions, daher startet die CI nicht von selbst. PR einmal schließen und wieder öffnen.
- Die Läufe nutzen dasselbe Claude-Kontingent wie die Reviews in #942. Bei erschöpftem Limit scheitert der Auftrag sichtbar im Issue.
- `STOP` als Datei `docs/claude/STOP` auf `main` schaltet Bauaufträge ab.
