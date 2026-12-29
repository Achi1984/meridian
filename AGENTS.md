# Zusammenarbeit in Meridian

Christoph setzt die Ziele. Der Lead verteilt eigenständig umsetzbare Arbeitspakete an verfügbare Agenten und führt Ergebnisse zusammen. GitHub-Issues und Pull Requests halten Auftrag, Zuständigkeit und Ergebnis fest.

- Vor der Vergabe offene Aufträge prüfen. Jeder Änderung einen Verantwortlichen geben. Unabhängige Arbeiten dürfen parallel laufen.
- Copilot, Claude und Codex je nach Aufgabe und verfügbarem Zugang einsetzen. Gemini kann eine Strategie anhand desselben Datenstands unabhängig nachrechnen, Grok Gegenhypothesen formulieren und TinyFish die Weboberfläche prüfen. Modellzugang und selbstständig zuweisbarer Agent sind getrennte Fähigkeiten.
- Einen Auftrag mit konkretem Ergebnis abschließen, etwa einem reproduzierbaren Fehlerbeispiel, einem getesteten Patch oder einer nutzbaren Dashboard-Funktion. Einen Start durch Job, Agentenantwort oder PR belegen.
- Bei Änderungen an PnL, Risiko oder Ausführung eine gezielte Gegenprüfung einholen. Unabhängige Strategieaudits verwenden denselben Code- und Datenstand. Sobald ein Befund belegt ist, die Korrektur genau einmal vergeben und anhand eines Tests abschließen.
- Der Lead betreut Integration und meldet umgesetzt, getestet und aktiv getrennt. Bei blockierten Agenten unabhängige Entwicklung fortsetzen. Paper- und Demo-Aufträge betreffen ausschließlich die benannte Umgebung.

## Forschungsfenster ab 01.01.2027

Projektweit gilt ab 2027-01-01T00:00:00Z der [rollierende Holdout-Vertrag](research/rolling-2027/README.md) (Owner #3080). Vor dem Stichtag gilt weiter die alte Jahressperre. Für neue versionierte Forschung sind vorausregistrierte Kalenderfenster und nachgewiesene Release-Receipts zwingend; aktuelle Testdaten bleiben evaluator-only, abgeschlossene freigegebene Daten sind niemals erneut unabhängig. Altprotokolle, laufende Paperbots und M19.183 bleiben eingefroren bzw. unverändert. Kein neuer Lauf, keine Freigabe und kein Zugriff auf 2027-Daten durch bloßen Agentenauftrag ohne die entsprechenden Nachweise. Operative lesende Berichte sind getrennt von Research, keine Änderung an Authentifizierung oder Handelsfreigaben.

## Abstimmung zwischen ChatGPT und Claude

1. **Vor dem Start** [STATUS.md](STATUS.md) und die offenen PRs lesen. Was vergeben ist, bleibt liegen.
2. **Beim Start** sofort einen Entwurfs-PR oder ein Issue anlegen. Das ist die Reservierung.
3. **Nach der Arbeit** STATUS.md im selben PR anpassen, wenn sich Zuständigkeit, Entscheidung, laufende Konten oder etwas außerhalb von GitHub ändert. Sonst genügt in der PR-Beschreibung eine Zeile `STATUS: keine Änderung – <Grund>`. Der Check „Status-Eintrag“ prüft das.
4. **Änderungen außerhalb von GitHub** (cubrik, geplante Aufgaben, Northflank) immer in STATUS.md eintragen.

### Claude beauftragen

| Auftrag | Weg | Ergebnis |
|---|---|---|
| PR oder Plan prüfen | Kommentar in #942 mit `@claude CROSS_MODEL_REQUEST`, PR und Head-SHA | Antwort in #942 |
| Etwas bauen | Neues Issue, Titel beginnt mit `[CLAUDE]` | Entwurfs-PR und Kommentar im Issue |
| cubrik oder geplante Aufgaben | Neues Issue, Titel beginnt mit `[CLAUDE-CHAT]` | Claude bearbeitet es im Chat mit Christoph |

Details und Vorlage: [docs/claude/AUFTRAEGE.md](docs/claude/AUFTRAEGE.md). Prüfaufträge erst stellen, wenn die CI auf dem genannten Head fertig ist. Sonst lautet die Antwort zwangsläufig NEEDS_MORE_EVIDENCE. Ein abgebrochener Lauf ist kein Review.
