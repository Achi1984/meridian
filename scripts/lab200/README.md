# V12.196–200 · Historische Runner-Studie

Nur Binance USD-M (BTC, ETH, SOL), keine Konten. Aus dem Projektstamm
`python3 -m unittest discover -s scripts/lab200` und mit GITHUB_SHA auf der
getesteten Revision `python3 scripts/lab200/runners.py older` bzw. `recent`.
V177-Archivprüfung und V190-Jahresgrenzen. Beide Jahre sind bereits bekannt.
Je 365 Tage ab 01.12.2024 bzw. 01.12.2025 UTC, zusätzlich die letzten
110 Tage neu gestartet. Überlappungen nie addieren. Ein echter neuer
Bestätigungszeitraum steht aus.

Neues gemeinsames Signal statt V195-Vorläufer: 15m-Schluss über dem Hoch
der vorigen 24 Kerzen bei mindestens doppeltem Medianvolumen der vorigen
96 Kerzen. Einstieg am Folge-Open. Je Coin 72h reserviert, auch nach Stopp
oder ausgelassenem Einstieg. Nur vollständige Slots. Keine Signaloptimierung.
Phase am Signal anhand der letzten 24h pro Coin, ab ±2 % auf/ab, sonst seitwärts.

- V196 kontrolliert 4h gegen 24/48/72h maximal. Stopp 1,5 % unter erstem Einstieg.
- V197 halbe Größe, zweite Hälfte nach Schluss mindestens 1 % über Einstieg zum nächsten Open, ursprünglicher Stopp bleibt.
- V198 wartet maximal 16 Kerzen auf Tief am/unter Ausbruchsniveau und Schluss am/über Niveau, Einstieg nächstes Open.
- V199 halbiert bei +2 %, Rest ab Folgekerze mit 1 % Abstand zum höchsten Hoch seit Ziel. Alter Stopp hat bei unklarer Reihenfolge Vorrang, auch bei Zielberührung. Gaps zum ungünstigeren Open.
- V197–199 jeweils einzeln gegen 48h ab ursprünglichem Slotbeginn.
- V200 vergleicht mit durchgehendem Halten gleicher Anfangsnominale in denselben Perpetuals. Pro Variante 1.000 USDT, je Markt 1/12 davon, keine Wiederanlage. 8 bp pro Seite inkl. Slippage, Funding nach historischen Sätzen auf Bestand vor Open zum Openpreis. Stress verdoppelt Gebühren und Slippage. Separat bis zu drei größte Nettogewinner entfernt. Drawdown auf 15m-Schlusswerten inkl. bezahlter Kosten, kein intrabar DD. Fills tragen Kerzenstart in UTC-ms, signierte Menge und Rohpreis.

screen ist nur eine wirtschaftliche Vorprüfung pro Fenster. Netto, Stress und ohne drei müssen jeweils positiv sein, Netto über Halten und Drawdown kleiner. Kein Signifikanznachweis, keine automatische Auswahl, keine Paper- oder Livefreigabe. Für weitere Prüfung alle Fenster und unabhängiges Review verlangen.
