# BTC-Short Compound · Funding im Paperjournal

**23.12.2026, 17:09 UTC.** Die fünf ungeklärten Stunden des ersten Short-Trades liegen zwischen zwei Abrechnungen. Im bestehenden Paper-Modell ergibt sich eine Korrektur von 0,00 USDT. Das Originaljournal und sein Warnvermerk bleiben unverändert.

Der [erfolgreiche Archivlauf](https://github.com/Achi1984/meridian/actions/runs/51391426952) enthält im [V12.149-Beleg](https://github.com/Achi1984/meridian/blob/72febf0ec8a2ab8e491c187b28c0210b52da5369/report.json) unter `repair.repairs.Short-1795896000000-1795928400000.evidence` die öffentlichen OKX-Abrechnungen am 28.11. um 16 Uhr sowie am 29.11. um 00 und 08 Uhr UTC. Der Short lief vom 28.11. um 20 Uhr bis 29.11. um 05 Uhr UTC. Nur die Gutschrift um 00 Uhr war fällig. Der Stunden-Open von 59.344,20 mal realisierter Rate 0,0000532574651682 mal Stückzahl ergibt die gebuchten 0,05329608 USDT. Von 01 bis 05 Uhr war keine zusätzliche Zahlung fällig. Der nachträgliche Beleg dient nur der Abrechnung.

|Geschlossene Paper-Trades|12 Abschlüsse in USDT|Ohne fünf beste|
|---|---:|---:|
|Gebühren 5 bp und Slippage 3 bp je Seite|+47,71|−27,19|
|Gebühren 10 bp und Slippage 6 bp je Seite|+39,37|−33,41|

Die Gebühren betragen 5,21 USDT, die Fundinggutschriften 0,16 USDT. Die ursprüngliche Stresszahl von +42,50 USDT verdoppelt nur die Gebühren. Hier sind die Mengen, Handelszeitpunkte, unverschobenen Ausführungspreise und Funding festgehalten. Der zweite Test berechnet die Slippage und Gebühren neu und entfernt die jeweils fünf höchsten Nettoergebnisse. Es erfolgt keine Fortschreibung veränderter Größen oder Stopps. Kein unabhängiger Strategietest. Das Ergebnis hängt stark von Gewinnern ab.

## Reproduktion

`python funding.py` prüft das vollständige 8h-Raster um den betroffenen Trade, Stundenkurse, Einstieg, bekannte Zahlung und den Nettoabgleich aller zwölf Trades des [öffentlichen Paper-Blobs](https://api.github.com/repos/Achi1984/meridian/git/blobs/5811edf28a73a4112e12be3e3509ace14c00faa6). Die übrigen elf Trades haben laut Journal keine offenen Fundingstunden. Keine private Kontenabfrage. `btc.json` enthält den genannten evidence-Abschnitt und die ursprünglichen Short-Trades als Zeilen mit entryBar, exitBar, entry, exit, fees.compound, funding.compound, net.compound und unverifiedFundingHours. Die [Modellannahmen](https://github.com/Achi1984/meridian/blob/5255565d08a038fd6d535f65b42e13c0a274f123/scripts/research/btc_compound_paper.py) verwenden den Eröffnungskurs der Abrechnungsstunde. Keine Aussage über echte Börsenabbuchungen.
