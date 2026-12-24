# M13.54 · Wie stabil sind die Ergebnisse in Seitwärtsphasen?

Alle fünf Konten erzielten in beiden Richtungen des BTC-Seitwärtsbands ein positives Nettoergebnis. Bei doppelten Kosten und nach Abzug der fünf besten Wochen je Gruppe blieben alle fünf bei leicht fallendem BTC positiv. Bei leicht steigendem BTC wurden alle fünf negativ.

| Konto | Trades BTC − / + | BTC − netto | BTC − ohne Top 5 | BTC + netto | BTC + ohne Top 5 |
|---|---:|---:|---:|---:|---:|
| Basis | 69 / 69 | 135,94 | 8,81 | 93,39 | −26,47 |
| Squeeze | 69 / 69 | 111,53 | 17,82 | 90,94 | −22,84 |
| Tiefenlimit | 66 / 62 | 136,41 | 12,31 | 78,28 | −28,37 |
| Funding | 69 / 69 | 141,41 | 13,38 | 119,05 | −8,90 |
| Kombination | 66 / 62 | 107,98 | 15,97 | 82,77 | −19,23 |

Beträge in USDT bei 20 Basispunkten je Seite. BTC − umfasst −5 % bis unter 0 %, BTC + über 0 % bis +5 %. Keiner der Einstiege lag bei exakt 0 %. Die Berechnung verwendet die Eröffnungskurse von BTCUSDT an D−31 und D−1. Der Abgleich mit den Tagesarchiven bestätigte die BTC-Zuordnung für alle 185 auswertbaren Ereignisse.

## Funding-Konto im Zeitverlauf

| Jahr | Trades | Netto 10 bp | Netto 20 bp | 20 bp ohne fünf beste Wochen des Jahres |
|---|---:|---:|---:|---:|
| 2022 | 8 | 27,56 | 26,24 | −15,50 |
| 2023 | 18 | 39,96 | 37,31 | −14,39 |
| 2024 | 30 | 79,36 | 74,25 | −5,63 |
| 2025 | 64 | 107,16 | 96,68 | −63,14 |
| 2026 bis 30. November | 18 | 29,14 | 25,98 | −27,97 |

Im Dezember 2021 gab es keinen Einstieg. Bei doppelten Kosten blieben vor 2024 aus 26 Trades nach Abzug der fünf besten Wochen −5,89 USDT, ab 2024 aus 112 Trades +17,76 USDT. Über die Gesamtperiode blieben +81,32 USDT. Die fünf besten Gesamtwochen trugen 37,71 % der Summe aller positiven Wochenergebnisse bei.

Die Rechnung zieht je Gruppe bis zu fünf positive Einstiegswochen ab. Kürzere Zeiträume werden dadurch stärker belastet. Für 2022 gab es insgesamt nur sieben belegte Wochen. Die Einzelwerte nach Abzug lassen sich nicht zum Gesamtwert addieren. Die Kontogrößen bleiben die des jeweiligen Ursprungslaufs. Alle fünf Konten teilen viele Einstiege, die Befunde sind deshalb voneinander abhängig. Es gibt keine Evidenz für starke Bullen- oder Bärenphasen außerhalb des Bands und keine neue Freigabe für einen Richtungsfilter.

## Nachvollziehbarkeit

Vorabplan #2375. Im Ordner evidence55 mit Python 3.10 oder höher ausführen.

    python -B phases.py
    python -B -m unittest test_phases

phases.csv enthält je Konto und Kostensatz den Gesamtwert, die drei Vorzeichen, die Jahre und die zeitliche Trennung zum 01.01.2024. Grenzfälle mit fünf Tagen Haltedauer über den Stichtag wären separat ausgewiesen. Die Zuordnung nach Einstieg erfolgt in UTC mit Wochen ab Montag. Das Skript prüft Prüfsummen, Tageskurse und die Übereinstimmung mit den archivierten Ergebnissen aus guard50.
