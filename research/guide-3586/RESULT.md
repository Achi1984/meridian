# Guide 3586 · Ergebnis vom 01.01.2027

**Keine Freigabe.** Die 4h-Grundregel ist stark von großen Gewinnen abhängig. Die separate Timingprüfung verfehlt die Schwelle des Guides schon vor einer Korrektur für Mehrfachtests.

| Markt / Zeitraum | Trades | Netto R | Kosten ×2 R |
|---|---:|---:|---:|
| BTC | 98 | 7,61 | 1,74 |
| ETH | 100 | 30,31 | 26,06 |
| SOL | 97 | 9,96 | 6,42 |
| Gesamt | 295 | 47,88 | 34,22 |
| 2024 | 99 | 23,37 | 19,17 |
| 2025 | 103 | −0,51 | −5,12 |
| Jan–Nov 2026 | 93 | 25,02 | 20,17 |
| Long | 145 | 48,93 | 41,84 |
| Short | 150 | −1,05 | −7,63 |

93 Gewinner, 0,162 R je Trade bzw. 0,116 R im Stress. Ohne die zehn besten Trades −42,14 R und im Stress −55,19 R. 2026 trugen Shorts +26,06 R und Longs −1,04 R bei. Daher wäre das nachträgliche Streichen von Shorts keine bestätigte Verbesserung. Die R-Summen überlappen zeitlich und sind keine Kontorenditen. Keine unabhängigen Testdaten. Kein Test des Gesamtportfolios.

[Grundlauf](https://github.com/Achi1984/meridian/actions/runs/53173753951) und [Wiederholung](https://github.com/Achi1984/meridian/actions/runs/53173979470) stimmen auf allen neun Datenständen überein. Je drei Marktversuche mit drei Zeitabschnitten. 19.170 Kerzen und 9.585 Abrechnungen. In baseline.txt stehen Markt, Jahr, Kerzen, Fundingzahlungen, Carry-Treffer, Trades, Netto-R, Stress-R und der Digest der geordneten Archivprüfsummen. In trades.csv bezeichnet end den Beginn der Ausstiegskerze UTC in Sekunden. Keine der Positionen musste zum Abschnittsende zwangsabgerechnet werden.

Separater Timingvergleich zum Kerzenschluss gemäß CONTROL.md, ohne Stoppausführung. Beobachtet 56,35 R, Median −5,73 R, 95. Perzentil 72,96 R. 97 von 1000 mindestens gleich gut, einzeln BTC 287, ETH 99, SOL 180. Andere Ausstiegspreise als im Grundlauf. Dies ist eine Sensitivitätsprüfung ohne unabhängige Bestätigung.

Carry erreichte 2024 an 115 BTC-, 145 ETH- und 173 SOL-Abrechnungsterminen die Fundingbedingungen. In 2025 und Jan–Nov 2026 jeweils null nach 21 Zahlungen Vorlauf je Abschnitt. Überlappende Fenster, keine Transaktionen. Keine Aussage über Kosten nach Basisänderung. Für Flush fehlen vollständige zeitgleiche OI- und Nachrichtendaten, für Solana-Tokens historische Wallet- und Verkaufsnachweise.

Reproduktion im Ordner mit Python 3.12 und Internetzugang zu data.binance.vision über python3 -m unittest -v, python3 replay.py und python3 control.py. Der temporäre Workflow wurde entfernt. Keine laufenden Dienste.