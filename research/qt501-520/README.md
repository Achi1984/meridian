# QT501–520 · Was unterscheidet große Gewinner von Verlusten?

Vorab #3680 auf #3678. Forschungsdiagnose auf bereits bekannten Daten. Keine Aktivierung. ALGO 120 im positiven BTC-Regime, Januar bis November 2024, 2025 und 2026. Volumen ist der interessanteste Prüfpunkt. Die fünfmalige Schwelle war vor dieser Rechnung festgelegt, aber die auffälligen Tage und die Volumenhypothese waren bereits bekannt. Keine unabhängige Bestätigung.

## Ergebnis

Geplantes Nominal je Einstieg 1.000 USDT, keine Wiederanlage. Anteilige Maker-Ausführung nach QT500. Direkteinstieg nur als zusätzliche Ausführungsdiagnose auf denselben Terminen. Beträge in USDT.

| Volumen mindestens 5× | Termine | Teilfüllung | Doppelte Kosten | Direkt | Teilfüllung ohne drei beste Beiträge |
|---|---:|---:|---:|---:|---:|
|2024|21|95,37|81,80|154,25|−30,91|
|2025|12|266,50|257,31|280,80|−6,32|
|2026|20|101,70|88,59|108,91|−93,93|

53 von 267 Terminen liefern 463,57 mit anteiligem Maker bzw. 543,95 bei direktem Einstieg. Die übrigen 214 Termine liefern im Teilfüllungsmodell −51,03. Die 53 enthalten nur fünf der zwölf großen Gewinner. 2026 bleiben ohne den 28. September 0,65 oder −8,78 bei doppelten Kosten. Die Wirkung eines anderen Einstiegs kann an verpassten Gewinnern liegen. Preisannahmen und verfügbare Liquidität sind keine Ausführungsbelege.

## Teilaufgaben

- QT501–505 übernehmen aus #3684 nur Merkmale vor dem Signal und aus QT500 den anteiligen Netto-PnL für ALGO. Weitere Märkte getrennt mit Kerzenmodell 2026. 302 Binance-USD-M-Tagesarchive mit Prüfsummen. Open Interest in Kontrakten als relative Änderung von 20 auf 5 Minuten vor dem Signal. Keine Vorwärtsauffüllung. Bei Konflikten unbekannt. Historische Zeitstempel ohne Nachweis der realen Zustellzeit. Funding-Änderung der letzten beiden vor Signal abgerechneten Raten.
- QT506–510 bilden je Gewinner ab 50 USDT bei Basiskosten ein Paar mit dem Verlust desselben Markts und Jahres an einem anderen UTC-Tag mit geringster absoluter Differenz im Rücklauf vom Hoch. Bei Gleichstand früherer Zeitpunkt. Wiederverwendung zulässig. Die Kontrollen dürfen zeitlich später liegen, da das Matching nur rückblickend erklärt. Claude #3681 bestätigte alle 14 Zuordnungen. Zwölf ALGO-Paare auf neun Gewinntagen und zwölf verschiedenen Verlustterminen. Nur zwei externe Paare.
- QT511–515 prüfen vier überlappende Merkmale einzeln. Volumen der letzten abgeschlossenen Viertelstunde relativ zum Median der 96 vorherigen Kerzen, sinkendes OI, sinkendes Funding sowie sinkendes OI bei positiver Stundenrendite. Letzteres ist nur ein indirekter Hinweis. Bei ALGO erfasst er drei große Gewinner. Direkt gemeldete Liquidationen sind separat in #3684 erfasst. Keine Summierung über Merkmale.
- QT516–520 vergleichen Kosten, Marktübertragung und Konzentration. Die Paare zeigen bei ALGO im Median 3,96× gegenüber 2,33× Volumen und +0,175 % gegenüber −0,143 % OI-Änderung. Das Volumen war neunmal, die OI-Änderung achtmal höher. Funding-Änderung fünfmal höher, fünfmal niedriger und zweimal gleich. Kein stabiler Nachweis für eine neue Regel. Bei ADA, DOT, XLM und XRP ergeben die 52 Termine mit mindestens fünffachem Volumen im Kerzenmodell zusammen +16,74 bzw. −22,00 bei doppelten Kosten. Kein Portfolioergebnis.

Basisannahmen aktiv 7 und passiv 2 bp, jeweils auch doppelt, mit Funding. groups.csv enthält alle Gruppen einschließlich unbekannter Werte. filled zählt von null verschiedene Nettoergebnisse als Näherung. aggregate.csv trennt ALGO und die vier weiteren Märkte. observations.csv liefert OI und Basisergebnisse, pairs.csv und contrast.csv die Paarvergleiche. days.csv ergänzt die nachträgliche Auslassung des besten Einstiegstages und die Direktkontrolle. Keine Parameterwahl aus den zahlreichen abhängigen Vergleichen.

## Reproduktion ab Branchwurzel

Python 3.11+, pandas, numpy, curl, Git und tar. Erster Lauf lädt öffentliche Archive. Keine Zugangsdaten.

```sh
git fetch origin pull/3684/head
tmp=$(mktemp -d)
git archive ec23a258334954827b2d6dbd16ed00cd685f36b6 research/btc171-180 research/btc191-200 | tar -x -C "$tmp"
cp -R research/qt501-520 research/qt481-500 "$tmp/research/"
cd "$tmp/research/qt501-520"
python compare.py
python report.py
python days.py
python -m unittest
```

Optional mit match_ref.py aus Claude-Lauf 53187958671 im Python-Pfad prüfen über `python -c 'from compare import run; from match_ref import match; run(match)'`.
