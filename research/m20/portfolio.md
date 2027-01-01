# M20.21–30 · Portfolio

[Quelle #2783](https://github.com/Achi1984/meridian/tree/79f79776782610a80e74b5300d5ad0e0cfb3dfdc/scripts/m19100) enthält vier eingefrorene Dateien `flows_{early,OKX}_{7,14}_215.csv`. Mit Python 3.11 im M20-Ordner `python portfolio.py /pfad/zu/scripts/m19100` und `python -m unittest test_portfolio` ausführen. Die Eingaben werden nach Normalisierung der Zeilenenden mit SHA-256 geprüft.

## M20.21, 28, 29 · Nachrechnung aus historischen Simulationen

Je 500 USDT in den beiden bereits separat berechneten Teilkonten algo_half und 183_half. Beide enthalten ALGO-Risiko. Gewinne und Verluste zum selben Zeitpunkt gemeinsam buchen. Kosten pro Seite und Funding sind im Quelldatensatz enthalten. Beträge in USDT.

| Zeitraum | bp | Netto | Realisierter Rückgang | Ohne 5 beste Buchungen | Ohne 5 beste UTC-Verkaufswochen |
|---|---:|---:|---:|---:|---:|
| 29.01.22–31.12.23 | 7 | −8,25 | 17,64 % | −347,77 | −282,50 |
| 29.01.22–31.12.23 | 14 | −84,04 | 21,10 % | −409,36 | −336,47 |
| 29.01.24–30.11.26 | 7 | 1.115,72 | 7,53 % | 803,72 | 490,36 |
| 29.01.24–30.11.26 | 14 | 975,10 | 8,25 % | 666,19 | 369,41 |

215 bzw. 335 Buchungen je Kostenfall. Einzelne Buchungen können denselben Basis-Trade betreffen. Das Entfernen der fünf besten Buchungen ist nur eine Näherung. Die Quellen enthalten keine offenen Bewertungen, Margin-Auslastung oder gemeinsamen Order-IDs. Bei 10.000 USDT wird nur linear skaliert. Markttiefe und Ausführbarkeit bleiben ungeprüft. Der frühe Verlust spricht gegen eine Freigabe.

## M20.22–27, 30 · Vergleichsrechnung vorbereitet

`simulate` erwartet einen lückenlosen UTC-Kalender je Zeitfenster mit täglichen Nettorenditen inklusive offener Positionen in Dezimalform. RE134 und RE146 jeweils einzeln und als 60-%-Kern mit 20 % Rotation und 20 % ALGO. Gold und verzinstes Cash als separater 50/50-Vergleich. Für USD-Bausteine sind USDT je USD an beiden Tagesgrenzen Pflicht. Für das erste Intervall ist der Vortagskurs erforderlich. BTC halten, feste Anfangsgewichte oder monatliche Rücksetzung mit zusätzlichen Bewegungskosten und Schlussverkauf. MR nur bei 100 vor Beginn geschlossenen Trades je Bot. M20.23 halbiert bei monatlicher Neugewichtung jedes Gewicht mit mindestens einer Korrelation ab 0,8 aus den vorigen 63 Tagen einmalig. Der Rest bleibt unverzinst. Bei fehlender Vorgeschichte oder undefinierter Korrelation bleibt die Variante vollständig liquide.

Diese Regeln wurden mit synthetischen Kontrollen getestet. Historische Vergleiche benötigen identisch abgegrenzte tägliche Bewertungen, tatsächliche Transferkosten, Wechselkurse und ausreichende MR-Historie. Keine Auswahl nach dem Ergebnis, keine Aktivierung.
