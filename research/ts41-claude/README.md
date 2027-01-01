# TS41 · Unabhängige Kontrolle der Kalender- und Fundinggrenzen (#3254, #3249)

Reine Python-Referenz (`ts41_reference.py`), keine Strategie, keine Marktdaten, keine Orders.
Tests: `python3 -m unittest research/ts41-claude/test_ts41_reference.py`

- 53 Wochen ab Montag 01.01.2024 (UTC); Signal Montag, Eintritt Dienstag 00:00, Austritt nächster Dienstag 00:00.
- Genau vier Positionen je Woche. PnL = Seite·Menge·(Austritt−Eintritt) + Funding − Kosten, in USD (Decimal).
- Funding nur für Slots in (Eintritt, Austritt]; Slot am Eintritt zählt nicht, Slot am Austritt zählt. Slots (8 h) werden auf UTC abgerundet normalisiert; doppelte oder fehlende Slots sind Fehler.
- Funding = −Seite·Menge·**Markpreis**·Rate (Rate > 0: Long zahlt).
- Kosten = Satz·(Eintrittswert + Austrittswert).

Annahmen (im Auftrag nicht festgelegt): Slotraster 8 h, „vier Positionen“ als vier Beine mit Seite ±1, Kostensatz als Parameter.
