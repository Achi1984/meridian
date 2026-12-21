# Meridian V12.98–102 · Jahresvergleich

[Ergebnisse](RESULTS.md) · [135 Varianten und Zeitfenster](results.csv) · [Einzelbeiträge](CONCENTRATION.md) · [Datenabdeckung](coverage.json) · [Eigenes Paperkonto](../corr97/README.md)

## Historische Daten

01.12.2025 bis einschließlich 30.11.2026 UTC, zwei Tage Vorlauf. Binance USD-M Monatsarchive mit SHA-256-Abgleich für jede Quelldatei. Der Workflow speichert die Quellen und Prüfsummen im Datenartefakt. Die feste Liste stammt aus dem Meridian-Snapshot vom 21.12.2026, dessen erste Seite als veraltet markiert war. Ausgeschlossen sind BTC, stabile und gedeckte Werte. Bei SHIB und PEPE werden die 1000er-Kontrakte verwendet. Fehlende Daten und die ungeklärte GRAM-Umstellung sind unter excluded ausgewiesen. Kein Nachrücken. Die Liste enthält nur nachträglich verfügbare Märkte und kann spätere Gewinner übergewichten.

## Vergleich

- Reversal Long nach bestätigter 15-Minuten-Kerze. Je Rechnung 5.000 USDT, höchstens fünf gleichzeitige Positionen und bis zu 1.000 USDT nominal je Coin. Priorität nach relativem Volumen, dann Symbol. Korrelation über 96 abgeschlossene Viertelstundenrenditen zu Bestandspositionen und gleichzeitig reservierten Orders. Ab Grenzwert wird gesperrt, bei undefinierter Korrelation ebenfalls. off deaktiviert diese Prüfung.
- Taker kauft am nächsten Open. Pro Seite 0,07 % einschließlich angenommener Slippage. Maker setzt ein Limit 0,05 % unter dem letzten Schluss, 0,02 % Einstiegskosten. Liegt das nächste Open am oder unter dem Limit, fällt die Order aus dem Post-only-Modell. Sonst muss der Kurs in dieser Viertelstunde strikt unter das Limit fallen. queue verlangt weitere 0,05 % Durchhandel. Ohne Ausführung verfällt die Order. Frei werdendes Kapital wird frühestens in der nächsten Kerze wieder verwendet. Beide Maker-Szenarien simulieren vollständige Fills am Limit. Orderbuch, Tickgröße, Warteschlangenplatz, Teilfüllungen, Latenz und Mindestkontrakte sind nicht rekonstruiert.
- Ausstieg als Taker nach 32 Kerzen ab Auftrag, bei Maker je nach Füllzeit etwa 465 bis 480 Minuten Haltedauer. Kein vorzeitiger Stop. Realisierte Fundingraten nach Einstieg bis einschließlich Ausstieg mit dem jeweiligen Eröffnungskurs als Näherung. Bei unbekannter Rate werden überspannende Einstiege als Datenlücke ausgeschlossen. Der Stresstest verdoppelt Gebühren und Slippage bei identischen Fills. Ohne Top 3 entfernt die größten positiven Abschlüsse ohne Neubelegung.
- year ist der durchgehende Jahreslauf. first und second sind jeweils sechs Monate mit eigenem Startkapital. march beginnt am 01.03.2026. Netto berücksichtigt offene Positionen abzüglich geschätzter Ausstiegskosten. Der maximale Drawdown verwendet die Equity am Viertelstundenschluss.
- core verwendet ALGO, ICP, ENA, LTC und ETC. broad nutzt alle verfügbaren Kandidaten. rotate wählt ab März zum Monatswechsel bis zu fünf Coins mit mindestens fünf Abschlüssen anhand des Nettoergebnisses bei doppelten Handelskosten in den drei vorangegangenen Kalendermonaten. Auswahlrechnung mit Taker ohne Korrelation. Auch negative Kandidaten können nachrücken. Bestehende Positionen laufen bis zum Zeitlimit. Diese Auswahl ist ein Test innerhalb der nachträglichen Rangliste. Die Varianten wurden ohne Korrektur für Mehrfachtests verglichen.
- Das neue Paperportfolio läuft separat mit OKX-Daten, Taker und 0,75. Es übernimmt keine historischen Erträge. Die Maker-Simulationen und der breitere Korb sind Forschungsvarianten.

## Reproduktion

```sh
export PYTHONPATH=scripts/lab102:scripts/basket96:scripts/reversal240:scripts
python3 -m unittest discover -s scripts/lab102
python3 scripts/lab102/panel102.py historical
python3 scripts/lab102/report102.py historical annual
python3 scripts/lab102/attribution102.py historical annual
```
