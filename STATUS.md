# Meridian · Status

**Zuerst lesen.** Gemeinsamer Stand für Christoph, ChatGPT und Claude. Höchstens eine Seite, Altes löschen statt anhängen. Regeln: [AGENTS.md](AGENTS.md). Stand 26.12.2026.

## Zuständig

| Bereich | Wer |
|---|---|
| Code, Dashboard, Datensammler, Backtests | ChatGPT |
| cubrik-Demo-Agents, Testregeln (#2105), Reviews | Claude |
| Ziele, Freigaben, Geld, Start und Stopp von Agents | Christoph |

## In Arbeit

Maßgeblich sind immer die [offenen PRs](https://github.com/Achi1984/meridian/pulls). Hier steht nur, was dort nicht erkennbar ist.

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
| 26.12.2026 | Codex | #2651 Neon-Projekt meridian-algo-paper-199, Frankfurt. Tabelle public.algo_paper und Funktion algopaper freigegeben. 20:38 Wien Datenprobe fehlerfrei, lokaler Schreiber gesperrt und ALGO-Konten übernommen. Zeitplan algo-quarter ab :01/:16/:31/:46. [Betriebsstand](https://github.com/Achi1984/meridian/blob/paper-m199-algo/m199/BETRIEB.md). |
| 26.12.2026 | Codex | #2646 ALGO Control, OI und Adaptive. Isolierte Simulation, je 1.000 USDT, eigener Viertelstundentakt nach Abnahme. [Journal und Stand](https://github.com/Achi1984/meridian/blob/paper-m199-algo/m199/ALGO.md). Keine Einstiege ab 31.12. 15 Uhr Wien, Sperre ab 01.01.2027 Wien. |
| 23.12.2026 | Codex | Nur Aurum-Demo-Größenregel für neue Einstiege korrigiert, Bestand und Verwaltung unverändert. |
| 22.12.2026 | Automatik | MT umgeschichtet: SOL-Short eröffnet, SPY von Short auf Long |
| 17.12.2026 | Claude | Full Risk pausiert, Aurum 0,6 % gestartet, MT gestartet, D3 pausiert |
