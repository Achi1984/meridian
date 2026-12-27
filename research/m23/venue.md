# M23.11–20 · Was erklärt der Handelsplatz?

**Alle 91 Einstiege des Jahres 2024 stimmen auf beiden Börsen in Instrument und Zeitpunkt überein.** Auf 100 USDT je Einstieg summieren sich die Nettogewinne auf 154,58 USDT bei OKX und 155,23 USDT bei Binance. Der Unterschied von 0,65 USDT ist klein gegenüber dem Rückgang der Ergebnisse ab 2025.

## Ausführung und Signalauswahl

[Die Tabelle](venues.csv) trennt drei Rechnungen. Zuerst werden die eingefrorenen OKX-Signale auf OKX bewertet. Anschließend werden dieselben Einstiege und Ausstiege mit Binance-Preisen und Binance-Funding bewertet. Im dritten Schritt erzeugen die Binance-Kerzen selbst die Signale nach der unveränderten M19.183-Regel. Die BTC/ETH-Phaseneinteilung bleibt dieselbe. Die folgende Übersicht gilt für sieben Basispunkte je Seite. Beträge in USDT sind summierte Einzelgeschäfte ohne Wiederanlage und keine Portfoliorendite.

| Einstiegsjahr | OKX | Binance bei identischen Aufträgen | Binance mit eigener Auswahl | Ausführungsbeitrag | Auswahlbeitrag |
|---|---:|---:|---:|---:|---:|
| 2024 | 154,58 | 155,23 | 155,23 | +0,65 | 0,00 |
| 2025 | 38,34 | 38,13 | 37,20 | −0,21 | −0,93 |
| 2026 bis November | 9,65 | 9,60 | 8,37 | −0,05 | −1,23 |
| Gesamt | 202,57 | 202,95 | 200,80 | +0,39 | −2,16 |

Die Jahreswerte folgen dem Einstieg. Die XRP-Position vom 31. Dezember 2024 bis 1. Januar 2025 zählt deshalb vollständig zu 2024. Frühere M19-Teilläufe verlangten, dass auch der Ausstieg innerhalb des Teilfensters liegt. Die Gesamtperiode umfasst den 29. Januar 2024 bis einschließlich 30. November 2026 UTC.

Für die 175 unveränderten Aufträge beträgt der Preisbeitrag bei Binance −0,146 USDT, der Fundingbeitrag +0,531 USDT. Die Gebühren sinken um 0,0001 USDT. Bei 14 Basispunkten je Seite ergeben sich insgesamt 177,91 USDT auf OKX, 178,29 USDT mit identischen Aufträgen auf Binance und 176,27 USDT bei eigener Binance-Auswahl.

## Überlappung und Grenzen

173 der 175 OKX- und 174 Binance-Einstiege stimmen überein. Nur diese 173 ergeben bei sieben Basispunkten einen Ausführungsbeitrag von +0,34 USDT für Binance. Am 12. Oktober 2025 wählte die Rotation um 00:15 UTC auf OKX DOGE und auf Binance ADA. Am 21. Mai 2026 erschien um 00:15 UTC ein weiteres DOGE-Signal nur auf OKX. Die geringe Zahl abweichender Entscheidungen erlaubt keine allgemeine Rangfolge der Börsen.

Die Rechnung nutzt Eröffnungskurse im 15-Minuten-Raster, eine Haltedauer von 24 Stunden und die drei Fundingtermine nach Einstieg bis einschließlich Ausstieg. Positive Fundingbeiträge bedeuten Gutschriften, Gebühren sind als abzuziehende Kosten ausgewiesen. Die Spalten venue und selection zeigen jeweils die Differenz zum vorangehenden Rechenschritt. Die Spalten matched vergleichen ausschließlich identische Aufträge beider Signallisten. Es gilt Netto = Brutto + Funding − Gebühren. Identische modellierte Kostensätze für beide Börsen lassen keinen Schluss auf die tatsächlich verfügbaren Kontogebühren, Slippage oder Ausführungsqualität zu.
