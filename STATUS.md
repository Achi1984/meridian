# Meridian · Status

**Zuerst lesen.** Gemeinsamer Stand für Christoph, ChatGPT und Claude. Höchstens eine Seite, Altes löschen statt anhängen. Regeln: [AGENTS.md](AGENTS.md). Stand 02.01.2027, Wien.

## Zuständig

| Bereich | Wer |
|---|---|
| Code, Dashboard, Datensammler, Backtests | ChatGPT |
| cubrik-Demo-Agents, Testregeln (#2105), Reviews | Claude |
| Ziele, Freigaben, Geld, Start und Stopp von Agents | Christoph |

## In Arbeit

- **Autonome Forschung [#3969](https://github.com/Achi1984/meridian/issues/3969)** · Seit 02.01.2027 prüft der bestehende Auftrag offene Ergebnisse und dokumentiert bei Prozessfehlern Ursache, Korrektur und Wirkung im nächsten passenden Lauf. Die Berichte um 08 und 20 Uhr Wien behalten die Top 10. Handelsregeln und Freigaben bleiben unverändert.

Maßgeblich sind immer die [offenen PRs](https://github.com/Achi1984/meridian/pulls). Hier steht nur, was dort nicht erkennbar ist.

- **Pionex #3084 / #3099** · Konto- und Bot-Abruf melden `APIKEY_EXPIRED`. Die Wallet wird bei Teilausfällen gesondert geprüft. Bis zum bestätigten Live-Abgleich bleibt die Risikodeckung offen.

- **M5 #3236** · [Zwischenarchiv](https://github.com/Achi1984/meridian/tree/352085f4d2145009d58d2b737d4b94e2edf4f30d). Early wird nur nach abschließendem Archivabgleich im gemeinsamen Lauf eingefroren. Die Quittung `archive/paper-bots/top100-runner-early/stopped.json` auf `paper-archive` ist maßgeblich. Eine verlorene Dashboard-Kopie wird nur bei identischen Journalen wiederhergestellt. Fehlt die Verlustbedingung, läuft Early weiter. Bei ungeklärtem Archivstatus pausieren nur die Early-Buchungen. Der Paarvergleich endet am letzten Early-Stand. Offene Positionen bleiben als offen erfasst. Die anderen Arme und Discovery laufen weiter.

## Paper-Betrieb und offene Entscheidungen

- **#3231** · [Inventur](research/paper-inventory-2026-12-30/README.md) mit 69 aktiven Zeitplänen vor ME1 und zehn unterschiedlichen Stoppkandidaten. [Archivprüfung und Lehren](research/paper-review-2026-12-30/README.md). Grid und Scalp bereits inaktiv. Stable A/B am 31.12. um 00:20 Wien [gestoppt](https://github.com/Achi1984/meridian/blob/5b35c9d9ac686d8129ad9b7b8a9a1bd288517039/archive/paper-bots/top100-runner-stable-ab/stopped.json). 28 Manifeste bestätigt, BTC-ZIP-Nachsicherung separat. Bei acht weiteren Kandidaten fehlen Belege oder eine Trennung von Vergleich und Datenversorgung.
- **Vorlage an Christoph** · Beide BTC-Carry-Arme nach 30 Tagen ohne neuen Trade, ein lückenhafter Wallet-Beleg und 19 nur mittelbar zuordenbare Jahresergebnisse. 14 negative historische Modellreihen und die Kapazitätsprobe separat behandeln. Frist 31.03.2027.
- **ME1 #3224 / #3225** · Januar als Techniklauf freigegeben, Wertung ab Februar. Zwischenstand auf paper-dashboard-data genehmigt. Keine Registry-Pflicht und keine Orders. [Erster erfolgreicher Lauf auf main](https://github.com/Achi1984/meridian/actions/runs/52859840667).
- **Trend BTC/ETH #3475** · Reiner Paper-Bot auf öffentlichen OKX-X-Perp-Daten, von Christoph am 01.01.2027 freigegeben, zuständig Claude. Erster Einstieg frühestens 02.01. 00:10 UTC, Auswertung ab 02.07.2027. [Regeln](research/OKX-XPERP-V1-STEP2-PREREGISTRATION.md). Demo-Variante gebaut, nicht gestartet. BTC-Daytrader unverändert, Auswertung bei 100 Abschlüssen, spätestens 30.04.2027.

## Entschieden

- **Owner-Entscheidung 01.01.2027 · [#3583](https://github.com/Achi1984/meridian/issues/3583)** Ab sofort dürfen beliebig viele Handelsideen parallel entwickelt und getestet werden. Die Wochenbegrenzung entfällt. Alle Versuche einschließlich verworfener Varianten je Ideenfamilie dokumentieren und Mehrfachtests bei der Bewertung berücksichtigen. Botfreigaben bleiben separat.

- **Depot #3170** · Freigabe für internen iOS-Test und lesenden Pionex-Abgleich auf dem bestehenden Dienst. Nur aktive, eindeutig gebundene Vollausstiege anzeigen. Keine Order oder Alarmänderung. Dienst f00530b aktiv. Bei Futures Lite ohne Positionsbindung nur Verfügbarkeit der Trigger prüfen, keine automatische Zuordnung. Rückfall über `PIONEX_READ_STOPS=0`.

- **Owner-Entscheidung 30.12.2026 · [#3231](https://github.com/Achi1984/meridian/issues/3231)** ersetzt #3080 und den [bisherigen Vertrag](research/rolling-2027/README.md) mit sofortiger Wirkung. Keine Jahressperre. Aktuelle Daten sind für Entwicklung, Backtests und Paper zulässig. Regeln und Kosten vor jedem Test festhalten, auch Fehlversuche zählen. Bereits für Entwicklung genutzte Daten sind kein unabhängiger Nachweis. M19.183 und geschützte Studien bleiben eingefroren. Nur Paper/Demo.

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
| 02.01.2027 | Claude | D2: Limit auf 2 Positionen je Instrument (Freigabe Christoph). Grund: das ETH-Long vom 31.12. wurde wegen der MT-Position auf ETH/USDC abgelehnt |
| 02.01.2027 | Codex | [#3946](https://github.com/Achi1984/meridian/issues/3946) · ChatGPT prüft stündlich QT/BTC, QF, TTF, Guide, WT und neue Strategien [NS](https://github.com/Achi1984/meridian/issues/3953). Berichte im Chat um 08 und 20 Uhr Wien sowie bei wichtigen Blockaden oder Durchbrüchen. Nur Offline-Forschung, keine Aktivierungen. |
| 31.12.2026 | Codex | #3404 · Build 37, 48adba74 mit Widget nach bestandenen Prüfungen einmalig über temporary_signing ausschließlich an Meridian Achi Intern. |
| 31.12.2026 | Codex | #3393 · Nach Build 35 einmalig 5d5cb568 mit XRP, Tacho, Kursverläufen, Positionsskala und Icons nach bestandenen Prüfungen über temporary_signing ausschließlich an Meridian Achi Intern. |
| 31.12.2026 | Codex | #3393 · Rollout #3391 auf bestehendem Northflank-Dienst freigegeben. Native Liquidationswarnung unter 5 % als Standard, 1–10 % pro bestätigtem Gerät. Web-Push unverändert. |
| 31.12.2026 | Codex | #3378 · Nach Build 34 einmalig dbd510c5 über temporary_signing nach bestandenen Prüfungen ausschließlich an Meridian Achi Intern. |
| 31.12.2026 | Codex | #3368 · Nach Build 33 (#3352) einmalige Freigabe für 862e9769 mit QF80 nach bestandenen Prüfungen über temporary_signing ausschließlich an Meridian Achi Intern. |
| 31.12.2026 | Codex | #3332 · M6.1 1f0926f1 einmalig über temporary_signing nach bestandenen Prüfungen ausschließlich an Meridian Achi Intern. Web-Push bleibt aktiv. |
| 31.12.2026 | Codex | #3301 · M6 7d8dc9e1 als Build 31 intern verteilt. |
| 31.12.2026 | Codex | #3236 / #3250 · Ein M5-Build nach Prüfungen intern freigegeben. App 001f41da, einmalig temporary_signing, ausschließlich Meridian Achi Intern. Build 30 intern verteilt, Testempfang bestätigt. |
| 30.12.2026 | Codex | #3226 · Ein interner Dashboard-Build freigegeben. Push-Berechtigung vor Gruppenzuweisung bei Apple prüfen. Build 27 intern verteilt. |
| 30.12.2026 | Codex | #3226 · Push-Korrektur für das bestehende Gateway freigegeben. Empfang pro Gerät bestätigen, Web-Push bleibt aktiv. |
| 30.12.2026 | Codex | #3220 · Freigabe zur internen Verteilung M4.28–33. Build 26 bereits intern verteilt. |
| 30.12.2026 | Codex | #3214 · Freigabe zur internen Verteilung der Heatmaps und Simulation. Build 25 bereits intern verteilt. |
| 30.12.2026 | Codex | #3204 · Ein interner TestFlight-Build für die serverseitige Simulation freigegeben. Upload und Gruppenzuweisung nach Prüfung. |
| 30.12.2026 | Codex | #3185 · Freigabe für separate private Chartmessungen auf Northflank und internen iOS-Build. Aktivierung und Prüfung siehe Issue. |
| 29.12.2026 | Codex | Interner iOS-Build 21 bei Apple hochgeladen. [Verteilung #3149](https://github.com/Achi1984/meridian/issues/3149) · [Ablauf](docs/ios/TESTFLIGHT.md). |
| 23.12.2026 | Codex | Nur Aurum-Demo-Größenregel für neue Einstiege korrigiert, Bestand und Verwaltung unverändert. |
| 22.12.2026 | Automatik | MT umgeschichtet: SOL-Short eröffnet, SPY von Short auf Long |
