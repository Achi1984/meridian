# BTC131–140 · Reicht die Gegenbewegung für die Kosten?

[Festlegung #3607](https://github.com/Achi1984/meridian/issues/3607) · [Fenster](events.csv) · [Richtungen und Kosten](results.csv)

**Entscheidung** · Als eigenständige Handelsregel zurückstellen. Auch der gefilterte Test verliert in jedem Jahr. Bei den 147 Signalen 2026 beträgt die mittlere Bewegung in Handelsrichtung vor Kosten +5,32 Basispunkte auf das Nominal, nach Kosten −16,68. Der rechnerische Kostenspielraum beträgt rund 2,66 bp je Seite vor Rundung und Zinseszinseffekt. In den Vorjahren war bereits der Bruttomittelwert negativ. Keine Auswahl neuer Parameter aus diesen Ergebnissen.

## BTC131–135 · Direkt gemeldete Liquidationen

35 archivierte Monatserste von Januar 2024 bis November 2026, 840 Stundenfenster. Jeweils erste 15 Minuten, Börsenzeit und Empfang beim Datenanbieter müssen im selben Fenster liegen. Bei 89 Fenstern ohne Meldung bleibt der tatsächliche Umfang unbekannt. Keine Aussage zu den restlichen Tagen. Meldungen sind Ausschnitte des Binance-Streams. Mehrere Stunden am selben Tag sind abhängig.

Dominante Seite nach Summe von Preis mal Menge. Sie muss in einem rollenden halboffenen 60-Sekunden-Fenster mindestens drei verschiedene Meldesekunden aufweisen. Gegen Verkäufe Long, gegen Käufe Short. Gleichstand oder fehlende Bestätigung ergibt kein Signal. Es gibt keine zusätzliche Voraussetzung zum Kursverlauf. BTC-Quoteumsatz dieser Viertelstunde mindestens Median der 20 vorherigen Tage zur gleichen UTC-Zeit im gefilterten Lauf. Ein gemeldetes Nullvolumen in der Historie betrifft ein Fenster ohne Signal. Nur positive Mediane zugelassen.

## BTC136–140 · Abrechnung

Minute 20 bis 55 derselben Stunde. Keine reguläre Fundinggrenze dazwischen. Kerzeneröffnungen als angenommene Preise, Markpreis-Stress wie BTC121. 1 % Margin insgesamt und 3×, 11 oder 22 Basispunkte pro Seite inklusive Slippage. r11 und r22 sind Marginrenditen. Kein Stressausfall bei BTC. Daher Bruttorendite auf Nominal = (2 × r11 − r22) / 3. Ergebnisse in % des Modellkontos bei 11 bp.

| Jahr | Alle | Rendite | Volumen ausreichend | Rendite |
|---|---:|---:|---:|---:|
| 2024 | 171 | −1,47 % | 128 | −1,02 % |
| 2025 | 163 | −1,17 % | 106 | −0,79 % |
| 2026 Jan–Nov | 147 | −0,73 % | 115 | −0,57 % |

[Guide20 #3599](https://github.com/Achi1984/meridian/pull/3599) untersucht eine andere Regel auf 20 Märkten mit Open-Interest-Abbau. Dort entfielen 75 von 76 Trades auf Long und nach Entfernen der besten zehn blieb −4,47 R. Hier werden direkte Meldungen auf BTC verwendet. Weder Stichproben noch Ergebniseinheiten werden vermischt.

## Reproduktion

Im Paket auf #3605 mit Python 3.11+, NumPy, pandas und curl. Leere Caches laden öffentliche Archive. Letzte Zeile optional mit side_ref.py aus [Copilot #3612](https://github.com/Achi1984/meridian/pull/3612) Stand aff48df9fbb1763ccc9449e0583c8a20bb844589 im PYTHONPATH. Alle 840 Fenster stimmten überein.

```sh
(cd ../btc101-110 && python fetch110.py)
python marks140.py
python events140.py
python report140.py
python -m unittest
python -c 'from side_ref import signal; from events140 import run; run(signal)'
```
