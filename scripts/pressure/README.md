# Rotation und Kaufdruck

[Vorabplan #2314](https://github.com/Achi1984/meridian/issues/2314). Kein neues Modell besteht die Anforderungen. Historische Forschung auf bereits untersuchten Jahren. Keine Kontoänderung, 2027 unangetastet.

## Ergebnis

1.000 USDT Start pro Variante und Block. Früher Block Dezember 2021 bis Dezember 2023, später Block Januar 2024 bis November 2026. Netto in USDT. Stress verdoppelt Gebühren und Slippage und lässt die fünf höchsten Portfoliotagesergebnisse dieser Kostenstufe aus, danach Kontoneuberechnung. Die Blöcke und Haltedauern nicht addieren.

|Montag 00 UTC bis Freitag 00 UTC|Netto früh|Netto spät|DD spät %|Spät 2×|Spät ohne fünf|Stress früh|Stress spät|
|---|---:|---:|---:|---:|---:|---:|---:|
|Bisherige Regel verlängert|14,78|69,73|4,00|59,16|12,05|−30,29|3,76|
|Bisherige nur bei ETH-Stärke|24,40|33,32|3,47|28,06|−14,67|−6,45|−18,11|
|Long|41,16|10,24|1,86|8,50|−14,33|−7,93|−15,62|
|Short|33,91|37,61|5,22|33,68|−17,18|−28,48|−20,33|
|Beide Richtungen|76,46|48,23|5,22|42,47|−7,12|−6,66|−12,01|
|Gegen ETH|23,72|62,79|2,62|51,08|12,19|−43,18|2,65|
|Gegen BTC|−1,14|52,30|3,62|40,72|7,28|−61,09|−2,55|

Laut [Gegenrechnung](https://github.com/Achi1984/meridian/issues/942#issuecomment-8001571325) wird der späte kombinierte Stress beim Weglassen eines einzelnen Termins in 15 von 52 Fällen bei der verlängerten Referenz und in 15 von 45 Fällen beim ETH-Paar null oder negativ.

Die ETH-Paare reduzieren im späten Block den Drawdown, bleiben aber unter der verlängerten Referenz. Früh hängt ihr Ergebnis von wenigen Gewinntagen ab. In zwölf Stunden bringt dieselbe Paarregel +13,45 / +8,91 gegenüber +4,69 / +28,40. In [#2313](https://github.com/Achi1984/meridian/pull/2313) lagen die Referenzwerte bei +4,85 / +26,01 auf 29 / 51 Terminen mit anderen Abdeckungsanforderungen und Minutenbewertung. Hier 28 / 53 aktive Termine bei zwölf Stunden, 28 / 52 bei 96 Stunden. results.csv enthält sämtliche Varianten. passed vergleicht strikt gegen die jeweilige Referenz, die sich selbst nicht schlagen kann. Gefordert sind je Block 30 aktive Montage, positives und höheres Netto, DD höchstens wie Referenz, keine Liquidation, positiver Stress.

## Daten und Grenzen

* Feste drei schwache Alt-Ränge aus #2313. Aus 257 geplanten Montagen bleiben für 12 h 101 / 149, für 96 h 101 / 147 Termine mit Preisen und Funding aller fünf Instrumente (coverage.csv). Rückblickende Ausfälle einschließlich FTT können verzerren. Keine Nachbesetzung.
* Nur 309/315 und 304/456 Alt-Beobachtungen haben alle Merkmale. Spät fehlen bei 149 Rängen beide vollständigen Spot-Tageswerte als Paar oder mindestens einer davon. Fehlende Daten bedeuten keine neue Position. Die bisherige Regel braucht keinen Spotmarkt. Die nachträgliche Kontrolle matched.csv sperrt auch bei der Referenz Ränge ohne vollständige Merkmale. Spät bei 96 h steigt deren Ergebnis auf +80,03 mit 2,68 % DD und +14,92 im Stress. Das verändert die Schlussfolgerung nicht.
* Freitag und Samstag UTC je Summe des Binance-USDT-Umsatzes und Anteil der von Käufern ausgelösten Geschäfte am Umsatz für Spot und USD-M Futures. features.csv speichert diese Umsätze und Anteile. Spotzuordnung über gleiches Symbol, bei 1000er-Kontrakten ohne Multiplikator außer 1000SATS. Keine vollständige historische Token-ID-Prüfung. Das misst Handelsdruck, keine Überweisung von BTC in Altcoins.
* CMC-Dominanz und DefiLlama-Stablecoin-Marktwert aus #2303, Samstag 00 UTC gegen sieben Tage zuvor. Kontrolle mit USDT- und USDC-Mengen (SplyCur aus [Coin Metrics](https://github.com/coinmetrics/data/tree/master/csv), usdt.csv und usdc.csv auf Datum und Menge gekürzt, letzte nutzbare Beobachtung 23.05.2026). Vorzeichen stimmen an 77 von 105 und 104 von 126 vergleichbaren Montagen überein. Keine verifizierte Zeitreihe für tatsächliche Nettoeinzahlungen an Börsen. Die archivierten Daten können rückwirkend revidiert worden sein.
* Stimmen +1 / −1 nach ETH gegen BTC (Freitag bis Sonntag UTC Open), sinkender BTC-Dominanz, steigendem Stablecoin-Marktwert, jeweils höherem Spot- und Futures-Kaufanteil des Altcoins gegen ETH. Gleichstand 0. Bei steigendem OI (Samstag 23:45 gegen Freitag 23:45) und Funding vor Sonntag ≤0 zusätzlich +1, bei positivem Funding −1, sonst 0. Ab +3 long, bis −3 short. effects.csv zeigt deskriptiv je Stimme das mittlere Netto eines gleichgewichteten Alt-ETH-Paares in Basispunkten, nur bei vollständigen Merkmalen, überlappende Beobachtungen. Keine unabhängigen Einzelnachweise.
* Die Referenz aus #2313 bleibt Alt short, ETH long bei steigender BTC-Dominanz, steigendem OI und nichtnegativem Funding. Je Alt ein Sechstel des Minimums aus 1.000 USDT, 90 % Kapital und 1 % Kapital geteilt durch die Distanz aus #2313. Bei Paaren gleich hoher Gegenwert in ETH bzw. BTC. Gegengeschäfte im selben Kontrakt werden saldiert. Dollarneutral bei Einstieg, Marktbeta und Basisrisiken bleiben. Ungehedgte Varianten haben weniger Bruttonominal. Je Seite 5 bp Gebühren und 5 bp Slippage auf Umsatz. Funding (Start,Ende] zum Markpreis. Gemeinsame stündliche Bewertung, Schließung bei Kontowert nach Kosten ≤5 % aktuellem Bruttonominal mit 1 % Zusatzkosten und Kontostopp. Keine Liquidation beobachtet. Intrastundenbewegungen, Marktimpact und Börsenstaffeln sind nicht abgebildet.

## Reproduktion

Python 3.12, numpy 2.3.5. Alle Replay-Eingaben im PR, unabhängig von der Laufzeit der GitHub-Artefakte. In scripts/pressure ausführen:

    cat signals.csv.?? >signals.csv
    cat context.csv.?? >context.csv
    for i in 0 1 2 3; do cat raw$i.?? | base64 -d >pressure$i.gz; done
    sha256sum -c inputs.sha256
    python -m unittest discover
    python study.py
    python diagnose.py
    python check.py

Für neue Erhebung pull.py für 0 bis 3 ausführen. [Archivlauf](https://github.com/Achi1984/meridian/actions/runs/51388181826). prepare.py erwartet den Ordner mit legs-Dateien aus #2311 und den Pfad zur daily.csv aus #2303. signals.csv ist identisch zu #2313. Neuabrufe können sich ändern. check.py prüft die Tabellen gegen Git.
