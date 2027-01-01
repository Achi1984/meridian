# Meridian-Vergleich · bekannte Daten bis November 2026

## Gleicher Nominalbetrag je Einstieg

Jänner bis November 2026, Binance USD-M. Durchschnittlicher Nettoertrag in Basispunkten je eingesetztem Nominal, ohne Wiederanlage. Die erste und zweite Zahl verwenden die jeweilige Kostenannahme pro Seite und deren Verdopplung. Gleiche Kostensätze jeweils nur innerhalb der Vergleichsgruppe verwenden. Die Strategien binden Kapital unterschiedlich lange und gehen unterschiedliches Risiko ein.

| Referenz | Ereignisse | Kosten je Seite in bp | Netto je Ereignis in bp | Bei doppelten Kosten in bp |
|---|---:|---:|---:|---:|
| ALGO 120 | 159 | 7 | −22,50 | −36,49 |
| ALGO 120 mit BTC-Aufwärtsfilter | 62 | 7 | +34,61 | +20,57 |
| ALGO 240 | 144 | 7 | −11,53 | −25,54 |
| ALGO 240 mit BTC-Aufwärtsfilter | 55 | 7 | +1,08 | −12,94 |
| QT341 early, Drei-Coin-Korb | 37 | 11 | +80,84 | +58,80 |

- [ALGO-Daten #3524](https://github.com/Achi1984/meridian/blob/5e91fc79d03ded703b20a8a09414698ffdb38898/research/btc21-30/transfer.csv) für ALGO, delay 0, year 2026, all und up. Rechnung je Zeile mit 10 × pnl1000 / trades. Der [Zeitvergleich](https://github.com/Achi1984/meridian/blob/5e91fc79d03ded703b20a8a09414698ffdb38898/research/btc21-30/README.md) relativiert den Filter. ALGO 120 mit Filter und Wiederanlage erzielte bei 7 bp je Seite 2024 von Jänner bis November −2,20 % gegenüber +25,54 % ungefiltert. 2026 im gleichen Monatsfenster waren es +21,48 % gegenüber −32,48 %. Ohne stärksten Monat fielen die +21,48 % auf −1,35 %.
- [QT341-Protokoll #3594](https://github.com/Achi1984/meridian/blob/5520e1812714e9c2b2c2053c7bab1f5923437932/research/qt341-360/ledger.csv) für early. Rechnung mit 10.000 × Mittelwert von basket_return / 3 zur Umrechnung von 3-facher Margin auf Nominal. Der [feste Vergleich](https://github.com/Achi1984/meridian/blob/5520e1812714e9c2b2c2053c7bab1f5923437932/research/qt341-360/README.md) mit 1 % Margin und 3× erreichte 1.008,88 USDT aus 1.000 bei 11 bp. Ohne besten Korb blieben 997,17 USDT. Die drei Positionen zählen zusammen als ein Ereignis. Der 26.06.2026 blieb wegen fehlender Marktdaten ausgeschlossen.

## Andere Messgrößen separat

[TS51 #3278](https://github.com/Achi1984/meridian/blob/4dd2d4d6ff9054db0f3be5935761d485cd869bf5/research/ts51/README.md) dokumentiert per 31.12.2026 für ALGO 120, ALGO 240 und WLD Basis 9, 8 und 22 abgeschlossene Modelltrades mit +68,42, +41,70 und +6,50 USDT. Bei doppelten Ausführungskosten und ohne die drei besten Trades bleiben +0,29, −30,37 und −15,83 USDT. Alle acht ALGO-240-Einstiege überlappen mit ALGO 120. Bei WLD lagen sämtliche modellierten Einstiege vor Signalempfang, im Median um 14,04 Minuten. Eine offene Position ist ausgeschlossen.

[RE134 #3474](https://github.com/Achi1984/meridian/blob/60c9637550efe54851b721485aa711e66bc8907f/research/qt02-20/README.md) ist eine defensive ETF-Referenz. Im Basisfall mit einer Sitzung Verzögerung vom 01.05.2020 bis 30.11.2026 ergab die Vollanlage 10,32 % p. a. bei 8,87 % maximalem Rückgang. Die dynamische Quote erreichte 6,92 % p. a. bei 7,59 % Rückgang. Diese Jahressätze sind mit Futures-Einzeltrades in R nicht direkt vergleichbar.
