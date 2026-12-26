# RE11–15 · Drei externe Handelsjournale

**Kein Echtgeldnachweis.** Die drei GitHub-Projekte veröffentlichen historische Simulationen. Die Reihen unterscheiden sich in Währung, Kapital, Risikobudget und Laufzeit. Ihre absoluten Beträge lassen sich weder addieren noch als Rangliste lesen.

## RE11 · Auswahl und Herkunft

Priorität hatten mehrjährige Zeitreihen mit datierten Ausführungen, Kursen, Mengen und nachrechenbaren Beträgen. Nach Prüfung des Schemas wurde im indischen Aktienprojekt die ausdrücklich als real_data markierte Variante verwendet. Der zunächst gefundene Standardexport enthielt Platzhaltersymbole. Das zusätzliche OBV-Journal umfasst weniger als zwei vollständige Jahre. Die Auswahl ist explorativ. Zwei neue Quellen haben mehr als zwei Jahre Historie, die dritte dient als kürzerer Vergleich.

| Lokaler Pfad unter dem Eingabeordner | Festgeschriebener Export | Dokumentation |
|---|---|---|
| btc/trades.csv | [BTC-Donchian](https://github.com/Ousnik-Pradhan/btc-donchian-breakout-strategy/blob/6daa0b7f848c73835ec89ae7c3e06d977620f8b4/results_2020_to_2026_available/trades.csv) | [Ousnik-Pradhan](https://github.com/Ousnik-Pradhan/btc-donchian-breakout-strategy/blob/6daa0b7f848c73835ec89ae7c3e06d977620f8b4/README.md) |
| india/trades.csv | [Monatliches Aktienportfolio](https://github.com/ninad164/auto-portfolio-management/blob/669b17e1e0374701b02a447184fff1a7b40bb250/reports/price_only_v1_real_data/trades.csv) | [ninad164](https://github.com/ninad164/auto-portfolio-management/blob/669b17e1e0374701b02a447184fff1a7b40bb250/README.md) |
| obv/obv_trades.csv | [On-Balance Volume](https://github.com/Franreno/Technical-Indicators-Analysis/blob/4936a645eb3fdde647c398d6a4d22a9ec684f23b/outputs/reports/individual_signals/obv_trades.csv) | [Franreno](https://github.com/Franreno/Technical-Indicators-Analysis/blob/4936a645eb3fdde647c398d6a4d22a9ec684f23b/README.md) |

## RE12 · BTC-Spot, Januar 2020 bis Mai 2026

Der Autor beschreibt einen Ausbruch über 20 Vierstunden-Schlusskurse mit EMA-200-Filter, ATR-Größe, 10-Kerzen-Ausstieg, Nachziehstopp und Risikopause. Der Backtest handelt zum selben Schlusskurs, der das Signal liefert. Das begünstigt potenziell die Ausführung. Die folgenden Beträge reproduzieren das Journal und belegen keine erreichbaren Fills.

Alle 241 Abschlüsse stimmen bei Preisen, Mengen, Gebühren, vom Kapital abhängigen Kaufbeträgen und Nettoergebnissen überein. Ausgehend von 10.000 USDT stehen 99 Gewinner 142 Verlierern gegenüber. Die mediane Haltedauer beträgt 52 Stunden. Am 19. Februar 2020 fehlt laut Quelldokumentation eine Vierstundenkerze. Vom 19. zum 20. Februar vergingen tatsächlich 24 Stunden statt der aus fünf beobachteten Kerzen errechneten 20 Stunden. Die Zeitstatistik verwendet verstrichene Stunden.

| BTC in USDT | Originalkosten | Doppelte Kosten |
|---|---:|---:|
| Brutto | 43.894,40 | 43.894,40 |
| Gebühren | 10.460,61 | 20.921,22 |
| Netto | 33.433,79 | 22.973,18 |
| Netto ohne fünf beste Wochen | 8.385,02 | −1.699,20 |

Bei separatem Ausschluss der fünf besten Wochen je Kalenderjahr liegen alle Jahresreste unter null, einschließlich des Teiljahres 2026. Die letzten beiden Perioden liefern bereits mit allen Wochen −5.575,24 USDT für 2025 und −101,99 USDT bis Mai 2026.

## RE13 · Indische Aktien, September 2007 bis Dezember 2025

Der Export enthält 4.318 Kauf- und Verkaufsbuchungen. Die PnL-Spalte ist durchgehend null. Geprüft wurden stattdessen Stückzahl mal Kurs, 0,20 % Transaktionskosten je Seite und die zugehörigen Zahlungsströme. Die ältesten Bestände jedes Symbols wurden zuerst ausgebucht. Jeder Verkauf zählt einmal, auch wenn er mehrere Kauflose bündelt. Kaufkosten werden proportional mit ausgebucht. Die Haltedauer je Verkauf ist stückgewichtet. Die Summe aller Zahlungsströme plus Anschaffungskosten der offenen Lose einschließlich Kaufgebühren stimmt mit dem realisierten FIFO-Ergebnis überein.

Die 2.293 Verkäufe ergeben 209.437.227,11 INR realisiert nach Kosten und 99.830.760,79 INR ohne fünf Spitzenwochen. **15 Symbole bleiben offen.** Monatliche Einzahlungen, schwankende Kapitalbasis, der Marktwert offener Bestände und die mögliche rückblickende Auswahl heutiger Indexmitglieder schließen eine Renditeaussage aus. Der außergewöhnlich hohe absolute Wert ist nur eine buchhalterische Kontrollgröße. Verwendet wurden Kalenderdaten ohne intratägliche Zeitangaben.

## RE14 · OBV, November 2023 bis Oktober 2025

23 vollständige Kauf-Verkauf-Paare. Der Export enthält kein Symbol. Die Dokumentation nennt TSLA als Standardeinstellung. Die Identität des Instruments ist im Journal selbst unbestätigt. Der Kauf investiert 99,9 % des eingesetzten Betrags, der Verkauf erhält 99,9 % des Erlöses. Aus 3.989,27 Bruttoeinheiten bleiben 3.481,21 nach Kosten und −6.464,40 ohne die fünf stärksten Wochen. Bei doppelten Kosten verbleiben −6.864,02 ohne diese Wochen. Die Zeitangaben sind Handelstage und gestatten keine Prüfung des tatsächlichen Ausführungskurses innerhalb des Tages.

## RE15 · Reproduktion und Grenzen

Die Originalmengen bleiben im Kostenstress fest. Höhere Gebühren können im realen Betrieb andere Positionsgrößen erfordern. Die fünf besten aktiven ISO-Verkaufswochen werden für jede Kostenstufe und jeden Zeitraum separat bestimmt. Jahreszeilen gruppieren nach Verkaufsjahr. Der Kontoverlauf wird dafür nicht neu gestartet. Die Wocheinteilung verwendet die Zeitangabe des jeweiligen Exports. Weniger als sechs Wochen ergeben keinen Rest. Es wurden weder Fremdprogramme ausgeführt noch historische Daten aus 2027 verwendet.

Die verlinkten Rohdateien unter den drei angegebenen relativen Pfaden speichern. Die SHA-256-Prüfsummen stehen in FILES in external200.py. Die lokale Berechnung benötigt nur die Python-Standardbibliothek.

    python external200.py /path/to/inputs
    python -m unittest test_external200

[Auswertung nach Jahr und Quelle](external200.csv)
