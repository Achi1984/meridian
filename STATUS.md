# Meridian · Status

**Zuerst lesen.** Gemeinsamer Stand für Christoph, ChatGPT und Claude. Höchstens eine Seite, Altes löschen statt anhängen. Regeln: [AGENTS.md](AGENTS.md). Stand 23.12.2026, 21:55 Wien.

## Zuständig

| Bereich | Wer |
|---|---|
| Code, Dashboard, Datensammler, Backtests | ChatGPT |
| cubrik-Demo-Agents, Testregeln (#2105), Reviews | Claude |
| Ziele, Freigaben, Geld, Start und Stopp von Agents | Christoph |

## In Arbeit

Maßgeblich sind immer die [offenen PRs](https://github.com/Achi1984/meridian/pulls). Hier steht nur, was dort nicht erkennbar ist.

- Bis 26.12.2026, 23:00: Claude vertritt Codex bei der Listing-Forschung M15.76–90 (#2512). Danach wieder Codex. [Übergabe](docs/handover/M15_UEBERGABE_CODEX.md).

## Offen, noch ohne Umsetzung

- **Vorschlag, nicht entschieden:** Reversal-Konten und V12.176 pausieren, Daten behalten. Jahrestests negativ (V12.151, V12.156, V12.177).

## Entschieden

- M13.01 (#2250, #2340) am 22.12. freigegeben, am 23.12. als Anweisung für künftige Aurum-Demoeinstiege gespeichert und zurückgelesen. Höchstens 40.000 USD nominal und 40 % des Kontostands, kleinere Grenzen haben Vorrang. Frühere Größenabweichung separat bewerten. Kein technischer Broker-Limitnachweis, erste tatsächliche Anwendung noch offen.

- P2 Listing-Short (#2143, #2144) prüft Tageslücken und Funding bis zum Stopp. Ungeklärte Abrechnungen bleiben vorläufig. Keine Änderung der Handelsregel.

- Nur Paper und Demo. PR #2102 wird nie gemergt.
- Neue cubrik-Agents starten nur nach bestandenem, vorab festgelegtem Backtest und mit Christophs Freigabe.
- Aktive cubrik-Agents: D2, Aurum, MT. Pausiert: D3, Full Risk.
- Nicht erneut testen ohne neue Begründung: Funding-Carry C1, relative Stärke X1, Überhitzung O1, Meme-Pump-Fade P1, D3-TP, UT-Bot-Filter, Squeeze, Sweep, RSI. Belege in #2105.
- Polymarket wird nicht weiter verfolgt.
- Termine: 02.01. Gold-Bewertung, 15.02. D2/D3-Auswertung, 16.06.2027 MT und Listing-Short.

## Änderungen außerhalb von GitHub

cubrik-Agents, geplante Aufgaben, Northflank. Neueste zuerst, höchstens zehn Einträge.

| Datum | Wer | Was |
|---|---|---|
| 26.12.2026 | Codex | #2533 M17.08–09: ChatGPT-Morgenbericht aktiv 27.–31.12.2026, 07:30 Wien, feste Version 0cb7b86a, OKX Spot nur lesend. Keine Orders oder Botänderungen. |
| 24.12.2026 | Codex | M13.30 Morgenprüfung lesend, 25.–31.12.2026 gegen 08 Uhr Wien. Keine Eingriffe in V12, Bots oder Vorwärtstests. #2359 |
| 23.12.2026 | Codex | Nur Aurum-Demo-Größenregel für neue Einstiege korrigiert, Bestand und Verwaltung unverändert. |
| 22.12.2026 | Automatik | MT umgeschichtet: SOL-Short eröffnet, SPY von Short auf Long |
| 17.12.2026 | Claude | Full Risk pausiert, Aurum 0,6 % gestartet, MT gestartet, D3 pausiert |
