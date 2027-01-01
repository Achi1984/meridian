# TS61–64 · Quote- und Zeitstempelprüfung

## Umfang und Ergebnis

Prüfstand: `main` aus dem Basisstand von PR #3282 (`ba38ef0a3379ecfd7a3eb926d76e372659645bcf`).
Geprüft wurden ausschließlich vorhandene Quellpfade und bereits gespeicherte Paper-Daten. Es
wurden weder Marktdaten abgerufen noch Tests gegen einen Markt ausgeführt. Dieses Audit ändert
keine Bot-, Workflow-, Paper- oder Betriebslogik.

**Ergebnis:** Die geprüften Reihen belegen bestätigte historische Kerzen und daraus berechnete
Paper-Transaktionen. Sie belegen weder ein tatsächliches Bid/Ask-Quote samt verfügbarer
Größe noch eine tatsächlich an der Börse ausgeführte Order. Volumen ist ein Kerzenaggregat,
kein ausführbares Buchvolumen. Zeitstempel bezeichnen überwiegend Kerzenbeginn oder lokale
Verarbeitung und nicht den Empfang eines einzelnen Marktquotes.

## ALGO 120 und 240

`scripts/v12/transfer.py:25-32,63-89` fragt die öffentlichen OKX-Endpunkte
`public/instruments`, `public/funding-rate-history` und `market/history-candles` ab. Der
15-Minuten-Kerzensatz enthält `time` (Kerzenbeginn), `open`, `high`, `low`, `close` und
`volume` aus OKX-Antwortfeld `row[5]`; `row[8] == "1"` wird als abgeschlossene Kerze
verlangt. Bei einem SWAP ist dieses `vol` die Kontraktmenge, nicht Bid-/Ask-Größe oder
Quote-Turnover (`row[6]` wäre `volCcy`). Die API-Antwort wird nicht mit lokalem Empfangszeitpunkt
oder Quote-Sequenznummer gespeichert.

| Arm | Code und gespeicherter Datensatz | Nachweis | Nicht nachgewiesen |
|---|---|---|---|
| ALGO 120 | `scripts/reversal120/paper.py:68-108`; Workflow `.github/workflows/algo-120.yml:42-55,72-88`; Zweig `v12-algo-120`, `state.json` Blob `c8b522867f6a859d86a3eb183cb8b388390219f1`, Beispiel `events/51051261553-1.json` Blob `c21667ca367638518bf9db7ac94a7847ab03a4a0` | Kerzen- und Funding-Zeitstempel, 15m OHLC/Volumen, Kontostand sowie modellierte `entry`/`exit_time`/`price`/Gebühr/Netto im Paper-Journal. | Bid, Ask, Book-Größe, Quote-Empfangszeit, Order-ID, Ausführungs-ID oder Börsenbestätigung. |
| ALGO 240 | `scripts/reversal240/paper.py:78-135`; Workflow `.github/workflows/algo-240.yml:42-55,72-88`; Zweig `v12-algo-240`, Beispiel `events/51075102471-1.json` Blob `3dd6723d4e24604190a672d33e6c31405ab96f0a` | Wie ALGO 120; die Paper-Ereignisse führen modellierte Preise und Kosten. Der Code eröffnet/schließt zum Kerzen-Open und verwendet pauschal 7 bp je Seite einschließlich Schlupf. | Dieselben Quote-, Empfangs- und tatsächlichen Ausführungsnachweise. |

Die README-Dateien der Arme sagen ausdrücklich „Keine Börsenaufträge“ und beschreiben den
Kerzen-Open-Einstieg/-Ausstieg sowie Gebühr und Schlupf
(`scripts/reversal120/README.md:3-7`, `scripts/reversal240/README.md:5-7`). Die gespeicherten
Felder `entry`, `price` und `exit_time` sind daher reproduzierbare Paper-Ausgaben, keine
Börsen-Fill-Quittungen.

## WLD

`scripts/research/wld_gate_run.py:26-47,80-98` liest `WLD-USDT-SWAP` aus OKX
`market/history-candles` (30m) und akzeptiert abgeschlossene Reihen (`row[8] == "1"`).
Gespeichert werden Kerzenbeginn, OHLC und `row[6]` als Basis-WLD-Volumen (`volCcy`); das
Ergebnis nennt zusätzlich die öffentlichen Funding- und Mark-Price-Candle-Quellen sowie einen
SHA-256 der kanonisierten Eingaben. Das ist ein prüfbarer Datenfingerabdruck, aber weder ein
Bid/Ask-Archiv noch ein Empfangsprotokoll. Die historische Ausgabedatei wird auf
`paper-dashboard-data/wld-gate-60d.json` veröffentlicht; der Workflow beschreibt ein
7-Tage-Artefakt mit `exchange-inputs.json`, das hier nicht als versionierte Eingabe vorliegt
(`.github/workflows/wld-gate-replay.yml:31-63`).

Das Replay markiert `entry_fill`/`exit_fill`, `side`, Gebühren und Schlupf in seinem Ledger
(`scripts/research/wld_gate_replay.py:35-52`). Diese Fills werden aus dem Folgekerzen-Open und
dem festgelegten Impact-Modell abgeleitet, nicht aus Quotes oder gemeldeten Börsenausführungen
(`scripts/research/wld_gate_replay.py:56-90,172-180`; `scripts/research/macd_cross_paper.py:133-157`).
Ein historischer Ergebnisdatensatz liegt auf `paper-dashboard-data/wld-gate-60d.json`
(Blob `9ce0b426740770a4c45127b1d6e373c4a6540b51`); der Bericht allein enthält nicht den
zugrundeliegenden Quote- oder Empfangsdatensatz.

Für den prospektiven WLD-Paperpfad sind `observed_ms`, `entry_receipt_ms` und
`exit_receipt_ms` lokale Zeitmarken des Verarbeitungslaufs. Sie werden nach dem Abruf gesetzt
und dem verarbeiteten Kerzenereignis zugeordnet; sie sind keine Exchange- oder Quote-
Empfangszeitstempel (`scripts/research/wld_breakout_forward.py:47-64,77-111`). Die Regeln
deklarieren außerdem ausdrücklich „no quote fills“ und „All fills are modeled“
(`scripts/research/wld_breakout_forward.py:17-24,117-123`).

## Feldbeleg nach Aussage

| Aussage | Vorhandener Beleg | Urteil |
|---|---|---|
| Historischer Kerzenpreis | OKX OHLC und Kerzenbeginn bei ALGO und WLD; abgeschlossene Kerzen werden validiert. | Belegt für die ausgewiesenen Kerzen, nicht als Quote zu einem Ausführungszeitpunkt. |
| Volumen | ALGO `row[5]` Kontrakte pro 15m-Kerze; WLD `row[6]` Basis-WLD pro 30m-Kerze. | Aggregiertes gehandeltes Volumen, keine verfügbare Bid-/Ask-Größe. |
| Echtes Bid/Ask | In den genannten Input-Schemata nicht vorhanden. | Nicht belegt. |
| Empfangszeit | ALGO speichert nur Kerzenzeit; WLD `observed_ms`/`*_receipt_ms` sind lokale Laufzeiten. | Kein einzelner Quote-Empfang belegt. |
| Fill | ALGO Paper-Ereignisse und WLD Replay-Ledger enthalten berechnete Preise/Kosten. | Modellierter Paper-Fill; keine Order-/Trade-ID oder Börsenbestätigung. |

## Synthetischer Marktseiten-Test

`test_quote_sides.py` ist ein deterministischer, offline Test der Konvention: ein Kauf nimmt die
Ask-Seite und Ask-Größe, ein Verkauf die Bid-Seite und Bid-Größe. Er macht keine API-Aufrufe und
prüft keine bestehende Bot-Implementierung; deren Quellen liefern die hierfür notwendigen
Quotes und tatsächlichen Empfangs-/Fill-Datensätze nicht.

```sh
python3 -m unittest discover -s research/ts61-copilot -p 'test_*.py' -v
```
