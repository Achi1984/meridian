# SA39–40 · Wie viel Glück steckt im besten Backtest?

**Die Kernzahlen der acht Nutzerbilder lassen sich reproduzieren.** Das Experiment illustriert den Auswahlfehler an absichtlich zufälligen Entscheidungen. Es misst keine Trefferwahrscheinlichkeit für Meridian.

## Nachrechnung

NumPy 2.3.5, PCG64, Seed 20261216. Der Post nennt den Zufallsgenerator, aber keine vollständige Aufrufreihenfolge. Zur Reproduktion wurden verschiedene Anordnungen und Datentypen verglichen. Passend war pro Jahr zuerst ein Vektor von 252 Marktbits, dann eine Matrix von 10.000 × 252 Positionsbits, jeweils über integers(0, 2) mit int8. Übereinstimmung ergibt +1 %, sonst −1 %. Der Zufallsstrom läuft ohne Neustart weiter. Die Auswahl vor dem zweiten Jahr folgt der Zahl der Gewinne, bei Gleichstand der kleineren Kontonummer. Für die ausgewiesenen Ränge teilen sich Gleichplatzierte den besten Rang. Keine Kosten oder Zinsen.

| Auswahl im ersten Jahr | Jahr 1 | Jahr 2 | Im zweiten Jahr positiv |
|---|---:|---:|---:|
| Sieger | +87,28 % | −14,15 % | 0 von 1 |
| Beste 10 | +67,91 % | +0,37 % | 4 von 10 |
| Beste 100 | +51,56 % | +2,14 % | 54 von 100 |
| Beste 1.000 | +31,11 % | +0,09 % | 486 von 1.000 |
| Alle | +0,10 % | −0,05 % | 4.703 von 10.000 |

Das Siegerkonto gewann 158 von 252 Tagen und alle zwölf Blöcke zu 21 Tagen. Sein Sharpe-Wert fiel von 4,16 auf −0,88 und der maximale Rückgang stieg von 5,91 % auf 25,89 %. Der Sieger fiel auf Rang 7.934. Ab dem frühestmöglichen Auswahlzeitpunkt wurden aus 10.000 USD nur 8.585 USD. Die 16.077 USD über beide Jahre enthalten den bereits beobachteten Gewinn. 36.504 USD setzen voraus, den zweiten Sieger vorab zu kennen.

Für eine vorab benannte Regel ist die Wahrscheinlichkeit von mindestens 158 Gewinntagen die Summe der Binomialwahrscheinlichkeiten von 158 bis 252 mit p = ½, also 0,003326 %. Für 10.000 unabhängige Regeln ergibt sich 28,29 % für mindestens einen solchen Treffer. Das bezieht sich nur auf die Gewinnanzahl. Es ist weder die Wahrscheinlichkeit für die gesamte Kurvenform noch die Wahrscheinlichkeit, dass eine bestimmte echte Strategie Zufall ist. Die ausgewählten 100 Konten haben im Folgesample weiterhin einen Erwartungswert von 0 % vor Kosten. Ihre beobachteten +2,14 % sind ein einzelner Simulationsausgang.

## Konsequenzen für Meridian

1. Jede tatsächlich erwogene Regel mit Datum, Markt, Variantenfamilie und Fehlschlägen festhalten. Die 314 Register-IDs messen keine Zahl unabhängiger Versuche.
2. Ergebnisse ab dokumentierter Auswahl separat zeigen. Die acht RE134-Vergleiche nutzen zwei gemeinsame Zeitfenster. Eine zweite Berechnung prüft die Rechnung, liefert aber keine neuen Marktbeobachtungen.
3. Bei ALGO 120 die zeitliche Belegkette vom Eingang bis zur vollen Ausführung verlangen. Bei MT nur damals verfügbare, bestätigte Einzelkontraktdaten als Vorwärtsbeleg zählen.
4. Eine neu ausgewählte Variante startet ihre eigene Vorwärtsreihe. Alte Verläufe und fehlende Zeiträume bleiben sichtbar.

Reproduktion mit `python luck39.py > luck.json` und `python -m unittest test_luck39`. Es wurden keine Meridian-Parameter anhand dieses Experiments gewählt.
