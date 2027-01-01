# Lässt sich die ALGO-Beobachtung übertragen?

[Vorabregeln #2321](https://github.com/Achi1984/meridian/issues/2321#issuecomment-8004962390) · [Top-100-Daten](https://github.com/Achi1984/meridian/actions/runs/51413021718) · [OKX-Beobachtungen](https://github.com/Achi1984/meridian/actions/runs/51413369729)

**Kein Kandidat für einen neuen Bot.** Dieselbe Long-Regel lieferte auf OKX am 22. Dezember drei positive ALGO-Trades. Beide Verluste kamen später gleichzeitig. Der historische Test auf Binance zeigt in beiden Zeiträumen schon vor Kosten Verluste. Ein einzelner Handelstag trennt Coin- und Zeiteffekt nicht.

## Papierbeobachtung auf OKX, 22.12.2026 UTC

|Einstieg|Netto USDT|24 h gegen BTC in Prozentpunkten|Volumen / Median|OI 1 h %|Funding bp|Umsatz 24 h Mio. USDT|Beschleunigung pp|
|---|---:|---:|---:|---:|---:|---:|---:|
|ALGO 09:30|+10,40|−1,55|5,86|+1,49|−0,60|10,39|−3,79|
|ALGO 16:15|+19,01|+5,17|4,78|−0,57|+0,04|12,86|−0,98|
|ALGO 20:45|+27,62|+4,16|3,79|−0,08|+0,04|14,99|−1,33|
|ENA 22:45|−71,42|−4,81|4,87|+0,41|−0,12|39,42|−0,15|
|ICP 22:45|−44,25|−3,59|1,96|−0,42|+1,00|5,40|−0,93|

BTC lag über 30 Tage bis zum Vortag bei −21,21 %. Alle fünf Signale sind bestätigt. ALGO war zweimal stärker als BTC und einmal schwächer. ENA erreichte trotz des höchsten Umsatzes und fast fünffachen Volumens den größten Verlust. Weder Funding noch OI trennen Gewinner von Verlusten. [Papierjournal-Auszug mit Quellcommits](paper.csv) aus #2319 und [Einstiegsmerkmale](cases.json) getrennt. OI vom letzten Messpunkt 15 Minuten vor Einstieg gegen 75 Minuten vorher. Der erste Abruf schloss den Endpunkt aus, im zweiten wurde die Abrufgrenze korrigiert. Nur die beiden vorher festgelegten Zeitpunkte werden verwendet. Das sind historische Rekonstruktionen ohne Beleg der damaligen API-Latenz.

## Historische Übertragung auf Binance USD-M

Je Block 1.000 simulierte USDT. 100 gleich große Plätze zu 10 USDT, keine Wiederanlage, höchstens ein Einstieg je Kontrakt und Quartalsfenster. Leere Plätze bleiben Cash. Ergebnisse in USDT. Kein laufendes Paperkonto.

|Zeitraum|Trades|Brutto|Kosten|Funding erhalten|Netto|Max. DD|2×|Ohne fünf|Beides|Positive Fenster|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|2022–23|608|−8,37|8,51|+0,22|−16,66|1,92 %|−25,16|−20,74|−29,17|1/8|
|2024–26|1.091|−15,79|15,26|+1,68|−29,37|4,64 %|−44,63|−41,58|−56,77|4/12|

[Ergebnisse](results.csv) · [Alle Gruppen, Quartale und Einzelcoins](groups.csv) · [Abdeckung](audit.csv). paid ist gezahltes Funding, negative Werte sind Gutschriften.

* Relative Stärke war in beiden Blöcken mit geringeren Verlusten verbunden. Spät betrug das mittlere Netto bei relativer Stärke −24,3 gegenüber −30,2 Basispunkten des eingesetzten Nominals. Kein positiver Filter.
* Volumen ab dem Dreifachen des Medians und steigendes OI schnitten früh schlechter, spät besser ab. Auch diese Gruppen verloren in beiden Blöcken. Die liquidere Hälfte nach Umsatz verlor in beiden Blöcken mehr. Nur 4 bzw. 9 Trades zeigten positive Beschleunigung.
* Seitwärtsphasen lieferten spät +6,31 USDT, bei doppelten Kosten −0,18 und kombiniert −8,66. In Aufwärtsphasen spät −27,85. Nur 20 Beobachtungsfenster mit überlappenden Marktereignissen. 1.699 Trades sind keine unabhängigen Versuche.
* In der späteren Stichprobe ALGO 4 Trades −0,06, ENA 10 Trades −0,14 und ICP 10 Trades +0,18. Zu wenige Beobachtungen für eine Auswahl. Die OKX-Ergebnisse und die Simulation nicht addieren.

## Regeln und Grenzen

* Januar, April, Juli und Oktober 2022–26, jeweils Tag 3 bis 9 UTC. Rang nach USDT-Umsatz des Vormonats ohne letzten Tag, mindestens 20 Tageswerte. Ausschlüsse wie #2307. Historische Kontrakte einschließlich später inaktiver Symbole. 470 verschiedene gehandelte Symbole. 2.000 Plätze, davon 252 ohne Signal, 41 mit Lücken im Rückblick und acht mit unzureichendem Fundingraster. Ohne Nachbesetzung. Unvollständige Archive können die Auswahl verzerren. Umsatz ist ein Näherungswert für Liquidität, keine Messung von Spread oder Tiefe.
* Long gemäß scripts/reversal240/paper.py. Hoch der letzten abgeschlossenen 15-Minuten-Kerze ≥102 % der Eröffnung eine Stunde zuvor, rote Kerze mit Schluss ≤99,5 % des Hochs und Volumen ≥1,5× Median der 96 vorherigen Kerzen. Einstieg zum nächsten Open, Ausstieg 16 Kerzen später. Funding nach Einstieg bis einschließlich Ausstieg auf den jeweiligen Open. Kosten inkl. Slippage 7 bzw. 14 bp je Seite. Ohne fünf entfernt je Kostenstufe die fünf besten Nettoabschlüsse. Drawdown auf synchronen Viertelstunden-Eröffnungen einschließlich hypothetischer Ausstiegskosten. Keine Intrabar-Spitzen, Mindestgrößen oder Verzögerungen. Die Platzgröße dient nur der Normalisierung.
* Vor Einstieg relative 24-h-Rendite gegen BTC, letzte gegen vorletzte Kerzenrendite, letzte vorherige Fundingrate, OI wie oben, BTC-30-Tage-Trend bis Vortag 00 UTC mit Grenzen ±5 %. Nur deskriptive Teilgruppen. Kriterium je Block mindestens 30 Trades, positiver kombinierter Stress und Mehrheit positiver Quartalsfenster. Keine Parametersuche, keine Daten aus 2027.

## Weitere Prüfungen und Reproduktion

[BTC-Short-Funding](funding.md) und [Rotation in Aufwärtsphasen](rotation.md) sind getrennte Untersuchungen. Kein Eingriff in Konten oder Journale.

Python 3.12, Standardbibliothek im Verzeichnis scripts/edge. Acht quarter-Pakete aus dem verlinkten GitHub-Lauf entpacken (90 Tage Aufbewahrung). Der Test nutzt die festgeschriebenen OKX-Werte. Alternativ neue Rohdateien mit python collect.py je Nummer 0–7, python cases.py und python universe.py mit dem Ordner der acht days-Dateien aus #2307 erzeugen. Archivänderungen und gzip-Zeitstempel ändern dann die Prüfsummen.

```bash
sha256sum -c inputs.sha256
python -m unittest discover -v
python funding.py
python rotation.py
python study.py
python check.py
```
