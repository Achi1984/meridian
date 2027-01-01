# BTC191–200 · Weitere Märkte und direkte Kaufliquidationen

Festlegung #3679 auf #3677. BTC190 unverändert. Januar bis November 2026 bei positivem BTC-Regime. Summe in USDT bei 1.000 Nominal je Einstieg. Keine Wiederanlage.

| Markt | Signale | Maker-Modell | Direkt | Maker bei doppelten Kosten | Maker ohne drei beste Beiträge |
|---|---:|---:|---:|---:|---:|
| DOT |64|50,58|−21,97|17,22|−61,99|
| XRP |31|45,22|−7,09|19,97|−98,04|

BTC191–194 erweitern die fixierte Regel um DOT und XRP. Tickannahmen 0,001 bzw. 0,0001 USDT. Einstieg eine Minute nach Signal. Maker-Limit 2 bp unter dem Open abgerundet. Nur bei strikt tieferem Tief vollständige Ausführung angenommen. Aktiver Verkauf 120 Minuten später, 2/7 bp und doppelt, inklusive Funding. Keine Warteschlange, Teilfüllungen oder beobachteten Geld-/Briefkurse. Ergebnisse kippen ohne die größten Gewinner. Kein Aufstieg in den Betrieb. ALGO, ADA und XLM 2026 stimmen mit BTC190 überein. ALGO 2024 und 2025 ergänzen den Diagnosezeitraum.

BTC195–196 erstellen panel.csv für #3680. Rendite der Stunde bis zur letzten abgeschlossenen Minute vor Signal. Volumenverhältnis und Rücklauf aus der letzten abgeschlossenen Viertelstunde. Letztes Funding und Differenz zum vorigen anhand der tatsächlichen Abrechnungszeitpunkte strikt vor Signal. Bei fehlendem Vorlauf keine Ersetzung. Der Finanzierungsbetrag des simulierten Trades folgt weiterhin dem gerundeten Modell aus BTC180.

BTC197–200 verwenden 77 öffentliche Tardis-Tagesdateien für Binance Futures, ausschließlich Monatserste. Eine beobachtete Kaufkaskade verlangt mindestens drei verschiedene Sekunden mit Kaufliquidationsmeldungen innerhalb eines halboffenen 60-Sekunden-Fensters. Gezählt wird innerhalb abgeschlossener UTC-Viertelstunden, Ereignis und Empfang müssen im Fenster liegen. Die Meldungen bilden nicht zwingend sämtliche Liquidationen ab. Von 7.392 Stichprobenfenstern erfüllen 294 das Kriterium. Dies beschreibt nur die Datenabdeckung und Häufigkeit. Nur sechs von 462 Signalen besitzen ein vollständig passendes 15-Minuten-Vorfenster im Archiv. Keines davon enthält eine Kaufkaskade. An den übrigen 456 Terminen ist sie unbekannt. Die drei auffälligen ALGO-Tage sind nicht abgedeckt. Keine Aussage über die Rendite nach Kaskaden. Copilot #3683 bestätigte alle Fensterzählungen.

## Reproduktion ab Branchwurzel

Python 3.11+, pandas, numpy, curl. Die erste Ausführung lädt öffentliche Binance- und Tardis-Archive. Prüfsummen in pins.txt und direct_pins.csv. Keine Zugangsdaten. Die vollständige events.csv entsteht lokal.

```sh
cd research/btc191-200
python expand.py
python pre.py
python cascade.py
python -m unittest
```

Optional mit peak_ref.py aus #3683 im Python-Pfad prüfen über `python -c 'from cascade import run; from peak_ref import peak; run(peak)'`.
