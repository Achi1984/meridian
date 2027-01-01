# Zwölf Stunden Altcoin-Short mit ETH-Absicherung

[Vorabregeln #2310](https://github.com/Achi1984/meridian/issues/2310). Keine Variante erfüllt die Hürden in beiden Blöcken. Keine Aktivierung. 2027 bleibt unangetastet.

## Ergebnis pro Konto

1.000 USDT Startkapital pro Variante und Block. Früh Dezember 2021 bis Dezember 2023, spät Januar 2024 bis November 2026. Netto in USDT nach Ausführung und Funding. DD in Prozent vom bisherigen Hoch. Stress verdoppelt Gebühren und Slippage und entfernt die fünf besten Portfoliotage der jeweiligen Kostenstufe mit vollständiger Neuberechnung. Kein Squeeze-Veto in dieser Tabelle.

|Einstieg und Zahl der Ränge|Netto früh|Netto spät|DD spät|Stress früh|Stress spät|
|---|---:|---:|---:|---:|---:|
|Bisherige #2309 Stichprobe wöchentlich 1|52,76|42,48|2,10|−45,49|−12,98|
|Wöchentlich 1|47,14|63,04|3,38|−59,06|−14,82|
|Wöchentlich 3|12,49|77,94|2,16|−76,25|−8,94|
|Wöchentlich 5|4,79|38,39|2,14|−83,58|−47,62|
|Täglich 1|−187,32|−139,60|18,93|−463,96|−373,62|
|Täglich 3|−333,44|−212,92|23,91|−571,85|−465,13|
|Täglich 5|−348,48|−263,27|27,95|−594,29|−536,72|
|Wöchentlich 3 gefiltert|−3,75|28,32|0,81|−18,52|2,21|
|Täglich 3 gefiltert|−29,32|−43,41|6,50|−102,54|−126,82|

Die [alte Rechnung](https://github.com/Achi1984/meridian/blob/cf538940280267f0a5c5657affd4b0e0f03a167c/scripts/hedge/results.csv) verlangte u.a. Beta-Daten des stärksten Coins und sieben Tage Abdeckung. Sie hat 75/59 Wochen und stündliche Risikobewertung. Für den direkten Vergleich hier gelten dieselben Datenanforderungen für alle fünf Ränge und ETH über zwölf Stunden (99/149 Wochen). Täglich 705/1.032 Tage, einschließlich der wöchentlichen Einstiege. Unterschiede der Handelshäufigkeit enthalten Wochentagseffekte.

In results.csv bedeutet filtered steigender CMC-BTC-Anteil von D−9 bis D−2, steigendes OI und nichtnegatives Funding. Pro Coin gilt base ohne Veto, known nur bei vollständigen Merkmalen und veto zusätzlich mit Sperre. Nur wöchentlich drei Ränge gefiltert im späten Block (52 Handelstage) besteht, base und known sind dort identisch. Mit Veto 47 Tage, +23,27 netto und −1,22 im Stress. Früh nur 24 Tage ohne Veto. Keine Liquidation in den ausgewerteten Hauptläufen. Mindestens 30 Tage, positives Netto und positiver Stress, keine Liquidation, DD höchstens wie wöchentlich ein Rang derselben Familie ohne Veto sind je Block gefordert.

## Risiko und nachträgliche Diagnosen

Das Veto sperrt bei zwei von fünf Merkmalen. OI in Kontrakten +10 % oder mehr in 24 h bis D−2 23:45 UTC, letztes Funding vor D−1 negativ, Umsatz D−2 mindestens doppelt so hoch wie im Mittel der sechs Vortage, absolute Tagesrendite je Umsatz unter den sechs höchsten Werten der 30, Renditeanstieg gegen Vortag mindestens fünf Prozentpunkte. Fehlende Daten blockieren ebenfalls. Liquidität wird angenähert, historische Orderbuchtiefe fehlt.

* factors.csv betrachtet alle fünf Ränge mit vollständigen Merkmalen einzeln. mean_bp ist das mittlere Netto in Basispunkten des Paarnominals. spike_pct misst nachträglich, wie oft der Alt-Markpreis mindestens 10 % über dem Einstieg lag. Das ist ein Risikohinweis, kein Nachweis erzwungener Eindeckungen. Gesperrt gegenüber zugelassen früh 7,43 % gegen 3,41 %, spät 17,77 % gegen 8,24 %. Höheres Risiko geht nicht zwangsläufig mit niedrigerem Netto einher. Beobachtungen teilen sich ETH und Marktphasen.
* weekdays.csv wiederholt zwei Varianten getrennt für jeden Wochentag (Montag = 0). Der feste Blockstart ist früh Mittwoch, spät Montag. Für drei gefilterte Ränge ist der späte Montag als einziger Wochentag im kombinierten Stress positiv. Früh ist kein Tag positiv. Keine nachträgliche Tagesauswahl.

## Daten und Modellgrenzen

Wie #2307 Rangfolge nach siebentägigem USDT-Umsatz D−8..D−2, daraus die schwächsten nach Rendite über diese Zeit. Historische Binance USD-M Symbole einschließlich Archivenden, manuelle Ausschlussliste. 17 Tage mit mindestens zwei möglichen fehlenden Top-30-Symbolen gesperrt (audit.csv). Nach Ergänzung von acht Tagen durch [Monatsarchive](https://github.com/Achi1984/meridian/actions/runs/51371417853) bleiben 72 Tage wegen Kurs-, Funding- oder Mark-Lücken ausgeschlossen (gaps.csv, teils mehrere Gründe pro Tag). Bei 24 davon fehlen weiterhin Markdaten chinesisch benannter Symbole. Diese rückblickende Auswahl kann Verluste ausblenden. Bei 1.735 Tagen vollständige Minuten-Mark-Opens, 13.07.2022 und 12.08.2024 stündlich.

Einstieg 00 UTC, Ausstieg 12 UTC zu Stunden-Opens. Markpreise nur für Risiko und Funding (0,12]. Pro besetztem Rang die Hälfte ETH long, Hälfte Alt short. Nominal je Paar = Minimum aus 1.000, 90 % Kapital und 1 % Kapital geteilt durch max(2 %, zweimal Stichprobenstreuung der sieben täglichen halben ETH-minus-Alt-Renditen), dann durch Anzahl vorgesehener Ränge teilen. Freie Plätze bleiben frei. DD und Margin gemeinsam, 5 bp Gebühr und 5 bp Slippage je Seite auf Umsatz. Bei Kontowert nach Schließkosten ≤5 % des aktuellen Bruttonominals sofortige Abwicklung zum Mark mit 1 % Zusatzkosten und Kontostopp. Modellannahmen ohne Börsenstaffeln, Intraminuten-Extreme, Mindestmengen oder Füllgarantie.

## Reproduktion

Python 3.12 und numpy 2.3.5. Im Ordner scripts/dailyhedge die acht legs-Dateien aus [Lauf 51366966348](https://github.com/Achi1984/meridian/actions/runs/51366966348) entpacken. Rohartefakte 30 Tage, Kopie im Replay 90 Tage. Danach ist ein neuer Abruf nötig, externe Daten können sich ändern.

    cat plan.csv.?? >plan.csv
    sha256sum -c plan.sha256
    sha256sum -c legs.sha256
    export OPENBLAS_NUM_THREADS=1
    python -m unittest discover
    python study.py
    python diagnose.py
    python check.py

Zur Neuerstellung der Planung days0.csv bis days7.csv aus Lauf 51344183535 mit archives.sha256 prüfen und prepare.py mit dem Pfad zu scripts/rotation/daily.csv aus #2303 ausführen. Für neue Marktdaten collect.py mit Indizes 0 bis 7 ausführen. repair.py anschließend erneut für supplement.jsonl ausführen. Gzip-Zeitstempel ändern die Archivprüfsummen bei Neuabruf. check.py prüft in einem Git-Checkout alle vier Ergebnistabellen. Ledger und Merkmale liegen im Replay-Artefakt.
