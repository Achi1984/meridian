# Zusammenarbeit in Meridian

Christoph setzt die Ziele. Der Lead verteilt eigenständig umsetzbare Arbeitspakete an verfügbare Agenten und führt Ergebnisse zusammen. GitHub-Issues und Pull Requests halten Auftrag, Zuständigkeit und Ergebnis fest.

- Vor der Vergabe offene Aufträge prüfen. Jeder Änderung einen Verantwortlichen geben. Unabhängige Arbeiten dürfen parallel laufen.
- Copilot, Claude und Codex je nach Aufgabe und verfügbarem Zugang einsetzen. Gemini kann eine Strategie anhand desselben Datenstands unabhängig nachrechnen, Grok Gegenhypothesen formulieren und TinyFish die Weboberfläche prüfen. Modellzugang und selbstständig zuweisbarer Agent sind getrennte Fähigkeiten.
- Einen Auftrag mit konkretem Ergebnis abschließen, etwa einem reproduzierbaren Fehlerbeispiel, einem getesteten Patch oder einer nutzbaren Dashboard-Funktion. Einen Start durch Job, Agentenantwort oder PR belegen.
- Bei Änderungen an PnL, Risiko oder Ausführung eine gezielte Gegenprüfung einholen. Unabhängige Strategieaudits verwenden denselben Code- und Datenstand. Sobald ein Befund belegt ist, die Korrektur genau einmal vergeben und anhand eines Tests abschließen.
- Der Lead betreut Integration und meldet umgesetzt, getestet und aktiv getrennt. Bei blockierten Agenten unabhängige Entwicklung fortsetzen. Paper- und Demo-Aufträge betreffen ausschließlich die benannte Umgebung.

## Entwicklung und Paper

**Owner-Entscheidung 30.12.2026 · [#3231](https://github.com/Achi1984/meridian/issues/3231)** ersetzt #3080 und den [bisherigen Vertrag](research/rolling-2027/README.md) mit sofortiger Wirkung. Keine Jahressperre. Aktuelle Daten sind für Entwicklung, Backtests und Paper zulässig. Regeln und Kosten vor jedem Test festhalten, auch Fehlversuche zählen. Bereits für Entwicklung genutzte Daten sind kein unabhängiger Nachweis.

**Owner-Entscheidung 01.01.2027 · [#3583](https://github.com/Achi1984/meridian/issues/3583)** Ab sofort dürfen beliebig viele Handelsideen parallel entwickelt und getestet werden. Die Wochenbegrenzung entfällt. Alle Versuche einschließlich verworfener Varianten je Ideenfamilie dokumentieren und Mehrfachtests bei der Bewertung berücksichtigen. Neue Bots brauchen einen bestandenen Backtest und die Freigabe des Owners. Alte Protokolle und Ergebnisse, M19.183 und geschützte Einzelstudien wie Funding Spread V4 Stage B bleiben unverändert. Datenqualität, Authentifizierung, Kosten- und Risikogrenzen gelten weiter. Nur Paper und Demo. Vor einem Stopp vollständiges öffentliches Archiv ohne private Daten anlegen, aus Git zurücklesen, Prüfsummen und Wiederanläufe prüfen. Grenzfälle gesammelt dem Owner vorlegen.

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
