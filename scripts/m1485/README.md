# M14.81–85 · Trägt der Listingeffekt über mehrere Jahre?

**Keine neue Paperfreigabe.** Momentum verdient im Jahr 2025 mehr als im gesamten Zeitraum. Ohne dieses Jahr bleiben −199,96 USDT. Das ist eine nachträgliche Diagnose. Keines der vier Modelle bleibt bei doppelten Ausführungskosten und gleichzeitigem Entfall der fünf besten Wochen positiv.

[Vorabplan #2453](https://github.com/Achi1984/meridian/issues/2453) · [Claude #2454](https://github.com/Achi1984/meridian/issues/2454) · [Zusatzdaten](https://github.com/Achi1984/meridian/actions/runs/51659936485). Historische Ereignisstudie, 01.12.2021 bis 30.11.2026 UTC. Frühere Daten aus #2329 waren bereits untersucht. 2027 bleibt reserviert.

## M14.81 · Welche Kontrakte fehlen?

567 USD-M-Symbole nach dem Altcoinfilter aus #2329, davon 564 mit mindestens einem vollständigen Ereignis. 118 dieser 564 Reihen enden vor dem Stichtag. Ein frühes Archivende allein belegt kein Delisting. Beispielsweise ist [ALPACA](https://www.binance.com/en/support/announcement/detail/0274f9d47da1437990bc13eb17b0ec99) mit sechs Beobachtungen vor der Einstellung enthalten. Keine Selektion über die heutige Handelbarkeit. Die Ausschlussliste ist eine Näherung, Symbolwechsel und erneute Listings können die Zuordnung verzerren.

[Kontrakte](contracts.csv) und [Abdeckung](coverage.csv) zeigen 3.829 Termine. 110 fehlen durch mindestens einen fehlenden Handelstag ab Archivbeginn bis zum Ausstieg, 62 durch unvollständiges Funding. Keine Ersatzkurse. Verzerrung möglich, insbesondere wenn Kontrakte während der Haltedauer verschwinden. D365 enthält eine andere Überlebendengruppe als D7. Der erste archivierte Handelstag dient als Näherung für das Listing des Kontrakts. Alter in UTC-Kalendertagen, kein Tokenalter.

## M14.82 · Mittelwert in USDT je 100 USDT Nominal

Einstieg zum Tagesopen am Stichtag, Ausstieg fünf Tage später. 7 bzw. 14 Basispunkte je Seite auf das jeweilige Nominal plus signiertes Funding zum Markpreis vom Einstieg exklusiv bis Ausstieg inklusiv. Keine Stops, Liquidation, Kapitalgrenze oder Wiederanlage. Summen sind keine handelbare Kontorendite. Der Short auf COAI an D7 verliert rechnerisch 845,90 USDT, obwohl 62,3 % der D7-Shorts gewinnen. Eine solche Position würde entsprechende zusätzliche Sicherheiten erfordern.

| Tag | n | Short | Long | Short doppelte Kosten |
|---|---:|---:|---:|---:|
|7|546|0,12|−0,40|−0,02|
|14|549|0,61|−0,89|0,47|
|30|549|0,78|−1,05|0,64|
|60|550|1,27|−1,54|1,13|
|90|534|−0,72|0,44|−0,86|
|180|503|−0,20|−0,08|−0,34|
|365|426|−0,72|0,44|−0,86|

[Alle Kennzahlen](age.csv). Der höchste beobachtete Mittelwert begründet keine Auswahl von D60.

## M14.83 · Open Interest und Funding

[Gruppen](group.csv) nach letzter Fundingrate am Vortag und OI-Änderung von 00 bis 23:45 UTC. Fehlende Werte separat. Positives Funding mit stagnierendem oder fallendem OI liefert Short an D14 +1,88, an D30 −1,64 und an D60 +0,83 USDT. Keine einheitliche Wirkung. Andere Messdauer als im stündlichen Veto aus #2452. Keine kausale Aussage. [Marktphasen](phase.csv) nach BTC-Open D−1 gegen D−31 mit Grenzen ±5 %. Volumen ist der Median der mittleren Tagesumsätze D−6 bis D−2, Tiefe der Median der jeweils kleineren Buchseite innerhalb 1 % beim letzten verfügbaren Snapshot des Vortags. Keine Garantie für ausführbare Preise.

## M14.84–85 · Vergleich auf denselben 2.562 Terminen ab D30

Momentum folgt dem Vorzeichen der Open-Veränderung D−21 bis D−1. Ausbruch folgt einem strikt neuen Hoch oder Tief des Opens D−1 gegenüber den vorherigen 20 Opens. Sonst kein Trade. Diese Regeln sind separate Referenzen auf denselben Daten. Sie testen keine bestehenden Botkonten. Beide Richtungen ohne Signalfilter als Kontrolle.

| Regel | Trades | Netto | 2× | Ohne beste fünf | Beides | Anteil Top 5 |
|---|---:|---:|---:|---:|---:|---:|
| Short |2562|324,98|−33,05|−1260,10|−1601,93|17,61 %|
| Long |2562|−1041,03|−1399,05|−2586,22|−2929,20|18,55 %|
| Momentum |2562|1444,16|1086,13|147,15|−193,20|18,94 %|
| Ausbruch |582|571,60|489,76|−127,84|−205,66|24,17 %|

[Summen](summary.csv) und [Jahre](years.csv). Wochen nach Eintritt ab Montag UTC, auch leere Wochen. Die fünf besten positiven Wochen jeder Kostenstufe werden separat entfernt. Der Anteil bezieht sich auf die Summe positiver Wochen. Verluste können den verbleibenden Gewinn vollständig aufzehren.

[Vergleiche](comparisons.csv) aus 5.000 gepaarten zirkulären Vierwochen-Blockstichproben, Seed 1485. Short minus Momentum −1,33 Prozentpunkte mit 95-%-Perzentilintervall [−5,49 bis +2,85]. Gegen Ausbruch −6,56 [−13,33 bis −0,78]. Alle vier 99-%-Intervalle enthalten null. Keine belastbare außergewöhnliche Konzentration, auch kein Gleichwertigkeitsnachweis. Wiederkehrende Coins über längere Zeiträume, Extremwerte und Regimewechsel begrenzen die Aussagekraft des Bootstraps. Er prüft die Anteilsdifferenz, keine Profitabilität.

## Reproduktion

Im Ordner mit Python 3.11+, pandas und numpy zunächst `python -m unittest discover`, dann `python study.py`. Die elf panel-Dateien enthalten die kompakten Ereignisdaten. Die vier Nettowerte je vollständigem Fall werden mit der separaten Claude-Funktion abgeglichen. Der Abgleich prüft die Gebühren und Fundingvorzeichen, nicht die Qualität der Rohdaten.

Für die Rekonstruktion aus #2329 liegen in ROOT days0–7.csv, extra0–7.jsonl, select30.py und noncrypto.txt. `python universe.py ROOT` erzeugt late.csv. fetch85.py mit Argument 0 bis 7 separat ausführen und late*.jsonl gegen late.sha256 prüfen. `python study.py ROOT ARCHIV` mit dem Verzeichnis der neuen JSONL-Dateien erzeugt die Panels erneut. Nur historische öffentliche Archive. Die GitHub-Abrufautomation liegt ausschließlich auf dem separaten Quellzweig.
