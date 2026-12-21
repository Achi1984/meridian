# V12.121–126 · Marktwechsel

[Marktbarometer](https://github.com/Achi1984/meridian/blob/v12-market126/Dashboard.md) · [Ergebnisse](https://github.com/Achi1984/meridian/blob/v12-report126/Study.md)

Die Auswertung beobachtet öffentliche Daten. Sie hat keinen Zugriff auf die Zustände der Bots. Der Marktbericht wird zweimal täglich aus abgeschlossenen OKX-Tageskerzen neu aufgebaut. Er verwendet die vor Monatsbeginn verfügbare CoinMarketCap-Auswahl. Das Barometer bleibt bei fehlenden Zeitreihen unklar. Die optionale Gesamtmarktdominanz ist eine Momentaufnahme von CoinGecko. Der Anteil am historischen Top-100-Korb ist eine andere Messgröße.

## Messung

- V12.121 nutzt die BTC- und Altcoin-Regeln aus bar120 mit mindestens 25 vollständigen Reihen über 200 Tage im historischen Monatskorb. Zwei Tagesmessungen müssen übereinstimmen.
- V12.122 markiert bei negativem 30-Tage-BTC-Trend eine positive Divergenz der Altcoins. Ihr Anteil über der 50-Tage-Linie steigt binnen einer Woche um mindestens zehn Prozentpunkte. ETH/BTC steigt über 30 Tage und mindestens die Hälfte der auswertbaren Altcoins schlägt BTC über 90 Tage.
- V12.123 misst relative Stärke im eigenen Korb mit Schwellen von 25 und 75 Prozent. Das ist eine eigene Näherung an die Altcoin Season. BTC-Anteil im Top-100-Korb zum letzten verfügbaren historischen Stichtag vor Monatsbeginn, verglichen mit dem Vormonat. [Fear & Greed von Alternative.me](https://alternative.me/crypto/fear-and-greed-index/) mit einem Tag Verzögerung im Test.
- V12.124 setzt ein höheres Tief der vorangegangenen sieben Tage gegenüber der Woche davor, einen Schluss über dem vorherigen Zehntageshoch und mindestens 10 Mio. USDT Tagesumsatz sowie 130 % des 20-Tage-Medians voraus. Short spiegelt den Ausbruch und die Wochenhochs.
- V12.125 vergleicht neue Einstiege, offene Positionen laufen bis zum Zeitlimit oder dem jeweiligen Kontostopp. long und short verwenden eine Richtung, both beide. switch eröffnet Long bei bullischer und Short bei bärischer Bestätigung, sonst keine neuen Positionen. bull kauft nur bei bullischer Bestätigung, early bei Frühwarnung, early_bull bei einem der beiden Signale. fear verlangt einen Wert unter 25, rotation sinkenden BTC-Anteil und steigendes ETH/BTC, season mindestens 75 % relative Stärke. Diese fünf Filter und bull sind Long-Filter.
- V12.126 stellt den Bericht separat im Dashboard bereit. Keine Änderung der Handelsrichtung laufender Bots.

## Modellgrenzen und Nachrechnung

Die GitHub-Action rotation126.yml enthält den Python-Suchpfad und die Aufrufe für die Wiederholung. Der PR verwendet einen festen Datensatz, der manuelle Lauf holt die öffentlichen Archive neu. Prüfsummen der Binance-Dateien stehen in hashes.json und repair.json. Lücken werden ausschließlich mit 24 vollständigen UTC-Stunden aus den Stundenarchiven ergänzt. Die statische Handelsauswahl verwirft Lücken über den gesamten Zeitraum. Das kann zu Überlebensverzerrung führen. Korbwechsel und historisch mehrfach verwendete Symbole können die Marktbreite verzerren.

Ein voller Tag Verzögerung zwischen Signal und Einstieg. Abrechnung zum Tagesanfang nach Funding. Finanzierung mit historischen Raten und dem Eröffnungskurs des jeweiligen Tages als Näherung des Markpreises. Je Seite 0,10 % aus angenommenen 0,05 % Gebühren und 0,05 % Ausführungskosten. Doppelte Kosten bei unveränderter Handelsfolge. Ohne beste drei entfernt die drei größten positiven Abschlüsse ohne Neusimulation. Maximal drei Positionen, nach Umsatz des Signaltages, je 20 % des kleineren Werts aus Startkapital und aktueller Equity. Zusätzlich 5 und 10 % nach Sichtung der Ergebnisse. Der tägliche Kontoschutz ist ein Szenario, kein Ersatz für die 15-Minuten-Risikoprüfung. Kein Intraday-Stopp, keine Liquidationssimulation, keine unbekannte Testperiode. 120 Versuche. Kein Anspruch auf Freigabe.
