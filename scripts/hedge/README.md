# Kontosimulation zur ETH-Absicherung

[Vorabplan #2308](https://github.com/Achi1984/meridian/issues/2308). Alle 17 Modelle je Stichprobe verfehlen die gemeinsame Hürde. Historische Forschung ohne Aktivierung. 2027 bleibt reserviert.

## Ergebnis

Netto je eigenständigem Konto in USDT bei 1.000 Startkapital. Früh Dezember 2021 bis Dezember 2023, spät Januar 2024 bis November 2026. Stress verdoppelt Gebühren und Slippage und entfernt die fünf besten Trades dieser Kostenstufe. DD misst den größten Rückgang gegenüber dem bis dahin höchsten Kontowert.

|Gruppe und Variante|Netto früh|Netto spät|DD spät|Stress früh|Stress spät|
|---|---:|---:|---:|---:|---:|
|Gefiltert 168 h fix|−295,38|922,86|18,36 %|−374,80|148,35|
|Gefiltert 12 h fix|−81,84|245,49|6,58 %|−124,79|17,56|
|Gefiltert 12 h dynamisch|−7,59|27,20|0,76 %|−24,04|3,51|
|Gefiltert 12 h mit Stopp und Warnung|−7,99|21,57|0,59 %|−24,44|−0,35|
|Alle 168 h fix|483,22|−936,67|96,80 %|−361,32|−927,11|
|Alle 12 h fix|428,41|207,09|29,41 %|−213,21|−278,30|
|Alle 12 h dynamisch|52,76|42,48|2,10 %|−45,49|−12,98|
|Alle 12 h mit Stopp|52,76|37,76|2,28 %|−45,49|−17,46|
|Alle 12 h mit Stopp und Warnung|19,49|32,98|1,97 %|−54,12|−21,23|

Nur 11 bzw. 12 Signale mit steigendem OI und BTC-Anteil sowie nichtnegativem Funding. Die Kontrollgruppe umfasst diese Signale und insgesamt 75 bzw. 59 Wochen. Die späte 168-h-Kontrolle endet beim 45. Trade (LIGHTUSDT ab 29.12.2025, Stunde 77). Bei doppelten Kosten entsteht rechnerisch ein Fehlbetrag von 32,15 USDT. Die Modellrechnung lässt Fehlbeträge sichtbar. Die geringere Exposition erklärt einen Teil der niedrigeren Schwankung. Der 12-h-Vergleich ist deskriptiv aus der vorab festgelegten Matrix ausgewählt. Alle 12/24/48/72-h-Varianten und beide Kostenstufen stehen in results.csv.

## Berechnung und Grenzen

* Daten und Filter wie [#2307](https://github.com/Achi1984/meridian/pull/2307), nur gemeinsame überprüfbare Wochen. Übernimmt dessen Ausfälle, historische Top-30-Unsicherheit und rückblickend bestimmte Archivenden. Alle Horizonte nutzen dieselbe Auswahl, auch falls Daten erst nach dem kurzen Ausstieg fehlen.
* 50 % schwächster Alt short, 50 % ETH long. Fix höchstens 1.000 USDT und 90 % aktuelles Kapital. Dynamisch zusätzlich höchstens 1 % des Kapitals geteilt durch max(2 %, zweimal Stichprobenstandardabweichung der sieben täglichen halben ETH-minus-Alt-Renditen D−8 bis D−2). Keine Garantie einer Verlustgrenze.
* stop prüft diese Distanz gegen den Bruttoverlust. warn ergänzt einen Alt-Anstieg um mindestens 5 % innerhalb einer Stunde mit mindestens 3 Prozentpunkten Abstand zu ETH. Vorrang hat der Stopp. Beide Beine schließen frühestens zum nächsten gemeinsamen Stunden-Open. Funding (Start,Ende] auf Markpreise, 5 bp Gebühr plus 5 bp Slippage pro Seite auf den Umsatz. Keine Ausführungstiefe, Rundungen oder Mindestmengen.
* Gemeinsame Margin, 100 % initial, bei stündlichem Kontowert nach hypothetischen Schließkosten höchstens 5 % des aktuellen Bruttonominals sofortige Abwicklung mit 1 % Zusatzkosten und Ende des Modellkontos. Modellannahmen, keine historischen Börsenstaffeln. Intrastunden-Spitzen fehlen. Kein Nachschuss.
* Je Kostenstufe fünf höchste realisierte Nettoergebnisse entfernen, Konto von vorn neu skalieren. Nach einer so vermiedenen Liquidation können weitere Signale folgen. pass_block erfordert ≥30 Trades, positives Netto und positiven kombinierten Stress, keine Liquidation in allen vier Läufen, Basis-DD höchstens wie 168 h. Beide Blöcke müssen bestehen.

## Wiederholung

Im Verzeichnis scripts/hedge mit Python 3.11+ die Dateien windows.jsonl.* aus scripts/shorts von 53e8907b4b7115fbe82e107f34cbbb7c4f6b04a1 sortiert zusammenfügen. Dann python -m unittest discover und python study.py /pfad/windows.jsonl sowie sha256sum -c checks.sha256. Die CI hinterlegt das Ledger für 30 Tage. signals.csv lässt sich mit python prepare.py /pfad/zu/scripts/shorts aus dem reproduzierten Ledger von #2307 und den acht Archivdateien aus Lauf 51344183535 erneut erzeugen. Das Skript überprüft die Archivprüfsummen. Der Replay gleicht alle 134 Referenztrades bei konstantem Nominal mit #2307 ab.
