# RE66–70 · Wie viel bringt das Ausstiegssignal?

**Kein Kandidat erfüllt alle acht Prüfungen.** Der SPY-Ausbruch begrenzt Verluste, gewinnt aber ab 2020 nur 33 der 72 rollierenden Jahresvergleiche gegen risikogewichtetes Halten. Bei QQQ bleibt der normale Ausbruch in beiden Perioden beim Gesamtertrag dahinter. Keine Freigabe und keine nachträgliche Regeländerung.

[Vorabplan](PLAN.md) in f0898f8 vor Auswertung · [Ergebnisse](scores.csv) · [Jahresgewichte](weights.csv) · [Jahre](annual.csv) · [Fenster](rolling.csv) · [Prüfung](gate.csv)

## RE66–67 · Nettoertrag / maximaler Rückgang in Prozent

Kumuliert, nach modellierten Basiskosten. Getrennte Konten mit je 1.000 USD. Schlusswerte inklusive Startkapital. SPY bildet den S&P 500 ab, QQQ den Nasdaq 100.

|ETF und Zeitraum|Halten|50 % ETF und Cash|Risikogewichteter ETF|Ausbruch|Halten und Ausbruch|
|---|---:|---:|---:|---:|---:|
|SPY 2015–19|71,95 / 19,34|33,27 / 10,15|23,22 / 15,13|32,03 / 9,06|50,64 / 13,14|
|SPY 2020–Nov. 2026|149,01 / 33,70|62,80 / 17,23|68,77 / 19,27|80,08 / 8,43|112,43 / 19,24|
|QQQ 2015–19|114,54 / 22,79|50,22 / 12,42|40,49 / 17,54|17,16 / 13,76|64,37 / 15,66|
|QQQ 2020–Nov. 2026|218,82 / 35,12|92,91 / 17,76|103,18 / 21,31|93,21 / 19,70|153,88 / 27,42|

Kauf nach Schluss über den vorigen 20 Schlusskursen, Verkauf unter den vorigen zehn. Ausführung zur nächsten Eröffnung. Am Periodenende Verkauf zum Schlusskurs. Risikogewicht aus 252 vorherigen täglichen Bruttorenditen inklusive Übernachtbewegung, jährlich auf höchstens 100 % festgelegt. Auch der feste 50-%-Anteil wird jährlich zurückgesetzt. Realisiertes Risiko weicht ab. Im zweiten Zeitraum beträgt die annualisierte Volatilität bei SPY 10,23 % für den Ausbruch und 11,55 % für den Risikovergleich. Die Mischung startet separat mit zweimal 500 USD ohne Umschichtung zwischen den Teilen.

## RE68–70 · Stabilität

Die 49 bzw. 72 Zwölfmonatsfenster überlappen und sind statistisch abhängig. Sie verwenden das fortlaufende Konto ab dem Vormonatsschluss. Renditen und Differenzen in annual.csv und rolling.csv sind Dezimalwerte. 2026 umfasst elf Monate. Je Order 3 Basispunkte plus 0,35 USD, im Stress 6 plus 0,70 USD. Verzögerung um einen weiteren Börsentag separat und mit Kostenstress. Bei beiden Belastungen sinkt der späte SPY-Gewinn auf 588,91 USD gegen 683,02 USD beim Risikovergleich. Ohne die fünf besten Verkaufswochen bleiben −5,24 USD, ohne die fünf besten Wochen nach täglicher Bewertung +285,91 USD.

Beide Konzentrationsprüfungen ziehen positive Wochenbeiträge in USD bei unveränderten übrigen Beiträgen ab. Bei wenigen Verkäufen entfernt die erste fast den gesamten Gewinn, insbesondere bei reinem Halten. Deshalb beide getrennt lesen. Die numerische Prüfung verlangt positives Netto vor und nach beiden Abzügen, Mehrertrag, keinen höheren Rückgang und mehr als die Hälfte gewonnener Fenster gegenüber dem Risikovergleich. Von acht Kombinationen je Familie und ETF bestehen bei SPY eine für den Ausbruch und zwei für die Mischung, bei QQQ keine. Die Mischung trägt teilweise erheblich mehr Risiko.

Daten und bereinigte Eröffnungen wie [RE56](../re5665/README.md), letzter Kurs 30.11.2026. Keine Daten ab 2027. Bruchteile, unverzinster Cashbestand, keine Hebel, Shorts, Finanzierung, Steuern oder Währungswechsel. Historische Simulation mit angenommenen Kosten. Tatsächliche Ausführungen und Verfügbarkeit beim Broker sind ungeprüft. Derselbe Datenbestand wie in RE56 liefert keine unabhängige Bestätigung.

## Reproduktion

Mit den Abhängigkeiten aus RE56 im Ordner research/re6670 zuerst `python -m unittest -q`, dann `python audit.py` ausführen. Die Quelldateien liegen im benachbarten RE56-Ordner oder werden über dessen Datenabruf bezogen. Der Abgleich gegen indices.csv kontrolliert Netto, Rückgang und bereinigte Verkaufswochen.

Claude #2810 prüft die Gewichtungsformel mit der Standardbibliothek. GitHub Copilot #2812 (cba82d4) berechnet Zeitfenster und #2813 (387ec2b) Wochenbeiträge unabhängig aus den Kontoständen. Die Referenzen nutzen dieselben Eingaben und validieren keine Marktdaten. 19 Tests, 24 Gewichte, 56 Wochenbereinigungen und 3.388 Fenster stimmten. Zwei Durchläufe produzierten fünf identische CSV-Dateien.
