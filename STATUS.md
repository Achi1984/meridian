# Meridian · Status

**Zuerst lesen.** Gemeinsamer Stand für Christoph, ChatGPT und Claude. Höchstens eine Seite, Altes löschen statt anhängen. Regeln: [AGENTS.md](AGENTS.md). Stand 22.12.2026, 08:00 Wien.

## Zuständig

| Bereich | Wer |
|---|---|
| Code, Dashboard, Datensammler, Backtests | ChatGPT |
| cubrik-Demo-Agents, Testregeln (#2105), Reviews | Claude |
| Ziele, Freigaben, Geld, Start und Stopp von Agents | Christoph |

## In Arbeit

Maßgeblich sind immer die [offenen PRs](https://github.com/Achi1984/meridian/pulls). Hier steht nur, was dort nicht erkennbar ist.

| Aufgabe | Wer | Wo |
|---|---|---|
| Modellauswahl für Claude-Reviews | ChatGPT | #2234 |
| Status-Datei und Bauaufträge an Claude | Claude | Branch `claude/status-und-auftraege` |

## Offen, noch ohne Umsetzung

- **Aurum handelt mit 10-facher Größe (Demo).** Eröffnet mit 1,1 statt rund 0,11 Lots. Zuständig Claude, wartet auf Christophs Freigabe. Ergebnisse dieses Trades nicht als Strategieleistung werten.
- **P2 Listing-Short:** Korrekturen #2143 (Datenlücken) und #2144 (Funding nach Stop) sind noch nicht gemergt. Zuständig ChatGPT.
- **Vorschlag, nicht entschieden:** Reversal-Konten und V12.176 pausieren, Daten behalten. Jahrestests negativ (V12.151, V12.156, V12.177).

## Entschieden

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
| 22.12.2026 | Automatik | MT umgeschichtet: SOL-Short eröffnet, SPY von Short auf Long |
| 17.12.2026 | Claude | Full Risk pausiert, Aurum 0,6 % gestartet, MT gestartet, D3 pausiert |
