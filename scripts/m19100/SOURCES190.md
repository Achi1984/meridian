# RE01–03 · Öffentliche Vergleichsdaten

## RE01 · Quelle und Einordnung

[HunterBreakOut, öffentliches Handelsjournal](https://github.com/HuntersAlgo/huntersalgo-results/blob/623c998f54a917d8e18366382af92e22fb755910/hunterbreakout/hunterbreakout-trades.json) · [Methodik des Herausgebers](https://github.com/HuntersAlgo/huntersalgo-results/blob/623c998f54a917d8e18366382af92e22fb755910/README.md)

Der Herausgeber bezeichnet die Daten als hypothetischen NinjaTrader-Backtest. Die 533 dokumentierten Abschlüsse betreffen NQ 06-26 vom 3. März 2025 bis zum 10. April 2026. Beide Kalenderjahre sind unvollständig. Die Quelle liefert weder verifizierte Echtgeldabrechnungen noch eine unabhängige Bestätigung der Vollständigkeit. Der Export enthält keine separaten Kostenfelder. Die Rohdatei bleibt beim Herausgeber. Für diese Analyse wurde ausschließlich die JSON-Datei als Datenquelle verarbeitet.

SHA-256 der geprüften Rohdatei `61ae48b864f5f79ba447f20ffd0e3ec18d06a01e65af0755b37206d954f440ba`.

## RE02 · Abgleich der veröffentlichten Abschlüsse

Die signierte Preisänderung mal 20 USD pro Punkt und Kontraktzahl reproduziert sämtliche Einzelbeträge und deren kumulierte Summe. Damit sind die Beträge als Bruttoergebnisse vor zusätzlichen Kosten zu behandeln. Die Drawdowns basieren auf den geschlossenen Trades. Die Wochen richten sich nach den angegebenen Ausstiegszeiten im Export. Es erfolgt keine Annahme zur Zeitzone.

| Zeitraum | Trades | Gewinn / Verlust | Brutto USD | Ohne fünf stärkste ISO-Wochen | Max. Rückgang USD |
|---|---:|---:|---:|---:|---:|
| 2025 ab 3. März | 401 | 276 / 125 | 32.035 | 22.645 | 1.980 |
| 2026 bis 10. April | 132 | 76 / 56 | 2.050 | −4.390 | 3.495 |
| Gesamter Export | 533 | 352 / 181 | 34.085 | 23.930 | 3.495 |

Die 262 Long-Trades erzielten 15.570 USD, die 271 Short-Trades 18.515 USD. Alle Positionen umfassen einen Kontrakt. Alle Einstiegszeitpunkte liegen im Dreiminutenraster von 09:48 bis 11:30 Uhr. Bei 439 von 533 Einträgen sind beide Zeitstempel identisch. Die dokumentierte Haltedauer hat daher einen Median von null Minuten und ein Maximum von 15 Minuten. Der Verlauf innerhalb derselben Kerze ist unbekannt. Die spätere Teilperiode enthält 114 solcher Fälle unter 132 Trades. Die Ausführbarkeit dieser kurzfristigen Signale lässt sich aus dem Export allein nicht bestätigen.

## RE03 · Was sich rekonstruieren lässt

Die häufigsten Werte aus den 401 Abschlüssen von 2025 sind ein Kontrakt, +255 USD bei Gewinn und −305 USD bei Verlust. 2026 stimmt die Größe in 132 von 132 Fällen. Bei bekanntem Ergebnisvorzeichen stimmen die Beträge in 75 von 76 Gewinnen und 56 von 56 Verlusten. Insgesamt stimmen Größe und bedingter Betrag bei 131 von 132 Trades überein.

Die Rechnung nutzt das Vorzeichen des bereits abgeschlossenen Trades. Sie beschreibt wiederkehrende Auszahlungsbeträge. Daraus folgt keine Vorhersage des Vorzeichens, des Einstiegs, der Handelsrichtung oder der tatsächlichen Stoppreihenfolge. Die historischen Werte wurden vor der Aufteilung bereits gesichtet. Die Teilperiode ist keine unberührte Strategievalidierung. Der mittlere Bruttogewinn je Abschluss fiel von 79,89 auf 15,53 USD. Eine Kapitalrendite wäre ohne Angaben zu Guthaben und Margin spekulativ.

## Reproduktion

Die oben verlinkte JSON-Rohdatei lokal speichern und im Arbeitsverzeichnis ausführen.

    python public190.py /path/hunterbreakout-trades.json
    python -m unittest test_public190

[Auswertung nach Jahr und Richtung](public190.csv). Keine Daten ab 2027, keine Order und kein Fremdcode.
