# M23.71–80 · Lassen sich die größten Gewinner früh erkennen?

**Keine neue Handelsregel.** Auf OKX waren nach vier Stunden 105 Signale netto positiv. Nur vier davon gehörten später zu den fünf besten. Ein früher Ausstieg bei Verlust hätte den fünften verpasst. Im früheren Binance-Zeitraum waren nach vier Stunden nur drei der fünf späteren Gewinner im Plus, bei 14 Basispunkten je Seite sogar nur zwei.

## Vergleich der vollständigen 72-Stunden-Verläufe

Die Tabelle zeigt 7 Basispunkte je Seite inklusive separater Funding-Abrechnung. Die ersten beiden Kennzahlen nach der Anzahl positiver Signale sind Mediane der Bruttokursänderung und des Volumenverhältnisses der ersten vier abgeschlossenen Stunden zu den vier Stunden vor Einstieg. Alle vier Ergebniswerte sind Nettosummen in USDT bei 100 USDT je Signal.

| Zeitraum und Gruppe | Netto positiv nach 4 h | Kurs nach 4 h | Volumenfaktor | 24 h | 48 h | 72 h | Dynamisch |
|---|---:|---:|---:|---:|---:|---:|---:|
| Binance 2022–23, Top 5 | 3/5 | 0,28 % | 1,57 | 119,96 | 108,85 | 105,44 | 106,63 |
| Binance 2022–23, übrige | 72/142 | 0,20 % | 0,90 | −153,83 | −78,28 | −80,08 | −155,09 |
| OKX 2024–Nov. 2026, Top 5 | 4/5 | 4,77 % | 1,53 | 99,85 | 103,63 | 92,34 | 124,77 |
| OKX 2024–Nov. 2026, übrige | 101/170 | 0,48 % | 1,12 | 102,72 | 348,79 | 445,35 | 148,37 |

Alle fünf OKX-Gewinner stammen aus 2024, vier davon aus November und Dezember. Auf Binance ergeben sich bei identischen Einstiegen und bei eigenständig berechneten Signalen für beide Kostensätze dieselben fünf Gewinner. Die Märkte teilen sich also dieselben Ereignisse.

Auf OKX verbesserte der dynamische Ausstieg vier der fünf Ergebnisse, im früheren Zeitraum keines. Der Zuwachs durch pauschales Halten bis Stunde 72 entfiel auf OKX vollständig auf die übrigen Signale. Die Top 5 verloren zusammen 7,50 USDT gegenüber Stunde 24. Bei längerer Haltedauer überlappen sich Einstiege, etwa bei XRP am 1. und 2. Dezember 2024. Die Summen beschreiben daher einzelne Gelegenheiten und lassen sich bei nur einer offenen Position nicht gemeinsam erzielen.

## Reproduktion

Nach der Erzeugung von `events.csv` schreibt `python winners71.py "$OUT"` die Datei `winners.csv`. Je Markt und Kostensatz werden die fünf höchsten Nettoergebnisse nach 24 Stunden einmalig ausgewählt. Bei Gleichstand entscheiden der frühere Einstieg und dann das Symbol. Diese rückblickende Auswahl bleibt für alle Vergleiche fix und fließt in keine Entscheidung ein. Die Spalten `fix48` und `fix72` setzen für jedes Signal dieselbe Haltedauer an. `dynamic` übernimmt die vorab definierte Regel aus `events51.py`. Die Spalten mit der Endung `_better` zählen Verbesserungen gegenüber 24 Stunden.
