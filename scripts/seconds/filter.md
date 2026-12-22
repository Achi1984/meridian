# CPI/NFP-Einstiegsfilter · #2288

**Kein belastbarer Nutzen.** Nur ein Termin änderte das Ergebnis. Beim CPI am 10.11.2026 entfielen im Volumenausbruch von Lab170 zwei Short-Einstiege um 13:45 UTC (BTC +0,90746 und ETH +1,82116 USDT). Im Vorfenster blieben 172 von 174 Trades. Netto sank das Ergebnis von −24,05 auf −26,78 USDT (Differenz −2,73). Im Testfenster blieben alle 189 Trades dieser Regel unverändert (−23,56 USDT). Bei allen anderen verfügbaren Regeln änderte sich in keinem Fenster ein Einstieg.

[Einzelvergleich](filter.csv) in USDT nach modellierten Gebühren, Slippage und historischem Funding. Jede Zeile ist eine eigenständige Simulation. Je 1.000 USDT Startkapital. Paare zählen einmal mit beiden Beinen. Varianten überlappen, Fenster werden separat gestartet. Keine Summierung. Keine Paper- oder Vorwärtsergebnisse.

- Vorfenster 03.11. bis 27.11.2026 exklusiv UTC, NFP am 06.11. und CPI am 10.11.
- Testfenster 27.11. bis 21.12.2026 exklusiv UTC, NFP am 04.12. und CPI am 10.12. Lab175-Volumenvarianten liegen nur hier vor.
- Für 2024–25 und den übrigen Teil 2026 liefern diese beiden Abrechnungen keine Daten. Vier Termine reichen nicht zur Freigabe. Die Sperre nutzt nur das Veröffentlichungsdatum, auch bei fehlenden Detailwerten.
- Regel gemäß [Vorabprotokoll](https://github.com/Achi1984/meridian/issues/2288#issuecomment-7968769225). Nur Einstiege mit at (UTC-Millisekunden) von 08:15 bis einschließlich 09:00 New Yorker Zeit ausschließen. Ausstiege, bestehende Positionen und Mengen bleiben unverändert. Kein Ersatztrade. excluded_net ist das vorzeichenbehaftete entfallene Netto, delta ist gefiltert minus ungefiltert.

## Reproduktion

Die Originaldateien [journal.csv](https://github.com/Achi1984/meridian/blob/777fe65c006e53d3bd337a7c31a9f9a74224387c/journal.csv) und [trades.json](https://github.com/Achi1984/meridian/blob/a9aa5d884131e6f5eb3dde27c1590446a742d58d/trades.json) unverändert in denselben Eingabeordner laden. Im Verzeichnis dieser Datei `python filter.py /pfad/zum/eingabeordner` und `python -m unittest test_filter` ausführen. Das Skript prüft SHA-256, Zeitfenster und Nettoabrechnung gegen Brutto plus Funding minus Kosten.
