# TTF151–180 | Verlustserien und Übertragbarkeit

[Vorabplan #3867](https://github.com/Achi1984/meridian/issues/3867) auf #3857. Die 24 Rechnungen nutzen bekannte Entwicklungsdaten 2022–2026. TTF135 bleibt Vergleichsmaßstab. Keine Freigabe.

## TTF151–155 · Rückgang und Erholung

Vom 31.03. bis 02.10.2024 fiel das Depot von 2718,38 auf 2001,08 USDT. Am 22.11.2024 überschritt es zum ersten Mal wieder das alte Hoch. Die Tabelle rechnet jeweils ab dem Schluss des Starttags bis zum Schluss des Endtags.

| Beitrag USDT | Rückgang in 185 Tagen | Aufholung in 51 Tagen |
|---|---:|---:|
| BTC | −351,39 | +314,69 |
| BNB | −156,91 | +51,07 |
| XRP | −87,71 | 0 |
| SOL | −76,98 | +19,97 |
| ETH | −28,25 | 0 |
| ADA | 0 | +635,01 |
| Kosten | −16,05 | −5,28 |
| Netto | −717,30 | +1015,47 |

An den 52 Tagen mit breitem Aufwärtssignal entstanden netto −668,85 USDT, in den übrigen Phasen zusammen −48,45. Während der Erholung trugen 30 Tage mit Aufwärtssignal +928,20 bei. Wochen ohne Funding/OI-Warnung lieferten zunächst −456,52 und danach +757,93. Wochen mit Warnung lieferten −260,78 und +257,54. Der Wechsel inklusive Gebühr und Kurslücke zählt zur neuen Wochenphase. Dies sind alternative Ergebnisaufteilungen, keine kausalen Wirkungen. Die schnelle Aufholung hing stark an ADA.

## TTF156–175 · Vorab festgelegte Regeln

Je 1000 USDT Spot. TTF135 mit wöchentlichen TTF30-Zielen, BTC-Derivatewarnung, Bärenmarktfilter und einmaliger unterwöchiger Halbierung bei Divergenz. Die Varianten ändern je eine Regel.

- TTF160 halbiert das Wochenziel zusätzlich nach zwei strikt negativen eigenen Kalenderwochen anhand der letzten drei Sonntagsschlusswerte. 30 aktive Halbierungen, davon 11 zusammen mit der BTC-Derivatewarnung.
- TTF165 halbiert bei positiver siebentägiger BTC-Rendite unter der Rendite der sieben Tage davor.
- TTF170 halbiert bei positivem BTC seit Montag-Open und einem Rückgang des BTC-Schlusses um mindestens eine einfache ATR14 vom höchsten Wochenschluss. Gemeinsames Limit mit der Divergenz von einer Kürzung je Woche. Sieben zusätzliche Auslöser. BTC ist ein Stellvertreter, ein Gewinn im Gesamtdepot ist nicht vorausgesetzt.
- TTF175 überträgt TTF135 und TTF160 auf LTC, LINK, DOT, ATOM und BCH. Sie ersetzen die fünf ursprünglichen Altcoins in dieser Reihenfolge. Die wöchentlichen Ränge, Phasen und tägliche Breite werden aus diesem Korb neu berechnet. BTC bleibt gleich. Beide Körbe sind rückblickend ausgewählt.

## TTF176–180 · Ausführung und Belastbarkeit

Endwerte in USDT. Rückgang nach Tagesabschluss. Die ersten beiden Kennzahlen verwenden 7 Basispunkte je Seite inklusive modellierter Reibung. 21 Basispunkte mit gleicher Ausführung, historischem Binance-Spot-Open um 01 Uhr oder einem Tag Verzögerung. Wochen- und Tagessignale bleiben an ihrem ursprünglichen Kalendertermin. Die Verlustserie beobachtet die tatsächliche simulierte Nettokurve. Kein Nachweis realer Fills oder Orderbuchtiefe.

| Korb und Regel | Ende | Rückgang | 21 bp | +1 Stunde | +24 Stunden |
|---|---:|---:|---:|---:|---:|
| Original TTF135 | 3155,56 | −26,39 % | 2879,62 | 2873,00 | 2661,94 |
| Original TTF160 | 2654,61 | −25,84 % | 2532,61 | 2456,86 | 2546,32 |
| Original TTF165 | 2593,65 | −22,26 % | 2377,95 | 2344,79 | 2240,74 |
| Original TTF170 | 2937,20 | −26,47 % | 2673,81 | 2681,81 | 2582,42 |
| Transfer TTF135 | 1612,47 | −22,82 % | 1484,27 | 1547,25 | 1470,02 |
| Transfer TTF160 | 1356,73 | −25,22 % | 1317,89 | 1338,91 | 1403,03 |

TTF160 kostet im Original 500,95 USDT für 0,54 Prozentpunkte weniger Rückgang. Im Transfer sinkt der Endwert und der Rückgang steigt. Entfernt man rechnerisch den Renditefaktor 2024 ohne Neusimulation, bleiben für TTF135 und TTF160 im Original 1739,64 und 1474,73, im Transfer 1027,41 und 875,98 USDT. Keine Variante erreicht 20 % maximalen Rückgang. Ergebnisse auf zwei Stellen aus den Berichtskennzahlen gerundet.

## Wiederholung

Im Verzeichnis research/ttf180 mit Python 3.11+ laufen `python -m unittest` und `python audit180.py` ohne Kursarchive. Für die Vollrechnung elf Tagesdateien gemäß ../ttf30 und BTC.hl gemäß ../ttf60 in data/ bereitstellen. Cubrik 1D gegen USDT vom 23.12.2020 bis 31.12.2026 UTC. `python experiment180.py` lädt öffentliche Stundenarchive über ../ttf150/hourly.py und curl. 00-Uhr-Kurse der benötigten Positionen werden gegen Tageseröffnungen abgeglichen. Die Rohdaten bleiben extern. results.json enthält Prüfsummen, alle Szenarien und Jahreswerte. daily.csv enthält die sechs 7-bp-Kurven. ttf135.csv und factors.csv belegen Attribution und Wochenfaktoren.

Alle vier TTF135-Kontrollen repliziert. Sieben Unit-Tests, unabhängige Bisektion für TTF160 zu 7 und 21 bp. Copilot #3873 bestätigte 522 Wochenfaktoren. Claude-Auftrag #3871 separat.
