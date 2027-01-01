# QT341–360 · Was kostet die Bestätigung nach vier Stunden?

[Festlegung #3588](https://github.com/Achi1984/meridian/issues/3588) · [Konten](accounts.csv) · [Protokoll](ledger.csv) · [Einzelrenditen](legs.csv) · [Abhängigkeit](dependence.csv)

**Entscheidung** · Kein Wechsel. Das Warten kostet im Basisszenario 0,32 Prozentpunkte. Der Filter kostet weitere 0,11 Punkte. Alle festen Varianten verlieren ohne ihren größten Gewinner. Das Kontrollkonto dient als Vergleich ohne Freigabe. Bereits bekannte Historie.

## QT341–345 · Identische Körbe

Kalender und drei Coins aus BTC81. Die Richtung und die Rangfolge um 00:15 UTC bleiben unverändert. early eröffnet um 00:20 ohne spätere Informationen. wait eröffnet alle Körbe um 04:05. outside eröffnet um 04:05 nur nach held oder reclaimed um 04:00. Die vierstündige Klassifikation steht bei early ausschließlich zur nachträglichen Diagnose. Gleiches Ende am dritten Folgetag 00:20. Das spätere Konto ist somit kürzer investiert. Kein Gegentrade. Keine nachträgliche Auswahl unter den Zeitpunkten.

## QT346–350 · Feste Vergleichskonten

Je 1.000 USDT, 1 % Gesamtmargin, 3×, drei gleiche Anteile. Historisches Funding, Markpreis-Stress und Gebühren samt Slippage von 11 oder 22 Basispunkten je Seite wie BTC81. Fehlende Markdaten am 26.06.2026 bleiben ausgeschlossen. 148 frühere Korbrenditen beider Jahre und Kostensätze im Toleranzbereich 1e-10 bestätigt. Kerzeneröffnungen sind modellierte Preise. Keine Ausführungsgarantie.

| Jan–Nov 2026 | Fälle | 11 bp | 22 bp | 11 bp ohne besten | 11 bp ohne beste drei |
|---|---:|---:|---:|---:|---:|
| early | 37 | 1.008,88 | 1.006,41 | 997,17 | 988,50 |
| wait | 37 | 1.005,68 | 1.003,22 | 994,39 | 986,29 |
| outside | 30 | 1.004,55 | 1.002,57 | 993,28 | 985,19 |

## QT351–355 · Kelly auf Portfolioebene

Eine gleichgewichtete Korbrendite pro Termin. Gemeinsames empirisches Logoptimum auf [0,1] aus vorangegangenen zulässigen Abschlüssen einschließlich ausgelassener Trades. Viertel des Optimums mal n/(n+30), maximal 1 % des Kontos an Margin. Minimum 30 Körbe, Mittelwert positiv. Immer mindestens vier Tage Abstand. 2025 liefert 37 bzw. 32 Startbeobachtungen. Die sechs Kelly-Konten bleiben wegen nichtpositiver historischer Mittel vor jeder zulässigen Entscheidung bei 1.000 USDT. Das bewertet die Zuteilung für diese Körbe. Andere Meridian-Strategien sind nicht einbezogen.

## QT356–360 · Gemeinsame Verluste und Gegenprobe

Die drei Rangplätze von outside hatten bei 11 bp im Mittel 0,63 paarweise Korrelation. Bei 13 von 30 Terminen verloren alle drei. Die Stichprobenvarianz des Korbs lag bei 0,08365 gegenüber 0,03818 unter Vernachlässigung der Kovarianzen. Die Rangplätze wechseln die Coins. Die Rechnung verwendet die gemeinsamen Renditen direkt. Keine zusätzliche Skalierung aus späteren Korrelationen.

[Claude #3589](https://github.com/Achi1984/meridian/actions/runs/53173364431) lieferte portfolio_ref.py. check360.py mit diesem Modul im PYTHONPATH verglich alle zulässigen Gewichte und 500 synthetische Historien erfolgreich.

## Wiederholung

Im Stamm dieses PR mit Python 3.11+, pandas, NumPy, Git, tar und curl. Gespeicherte Einzelrenditen genügen für die Konten. Optional vor portfolio360.py mit python legs360.py die Archive erneut prüfen und einlesen.

```sh
git fetch origin pull/3592/head
tmp=$(mktemp -d)
git archive e5f6b56191f95670d81cc0707524882e2ba3b4e4 research/btc111-120 research/btc81-90 research/btc71-80 research/btc02-10 research/btc-lead | tar -x -C "$tmp"
cp -R research/qt261-280 research/qt341-360 "$tmp/research/"
cd "$tmp/research/qt341-360"
python portfolio360.py
python -m unittest
```
