# TTF211–240 | Beschleunigung und frühe Gewinner

[Vorabplan #3889](https://github.com/Achi1984/meridian/issues/3889) auf #3888. Alle 32 Rechnungen nutzen bekannte Entwicklungsdaten 2022–2026. TTF135 bleibt Vergleichsmaßstab. Keine neue Handelsfreigabe.

## Regeln

TTF135 mit unveränderter Phasen-, Funding- und Risikologik. Nur eine Änderung je Vergleich mit der angegebenen Basis.

- TTF215 halbiert die Wochenquote ab der fünften zusammenhängenden Bull-Woche.
- TTF220 halbiert die Startwoche bei nicht positiver BTC-Siebentagesrendite zum Sonntagsschluss. Das traf nur am 05.06.2023 zu. Einer von fünf Fehlstarts erkannt, alle zwölf fortgesetzten Starts ohne Warnung. Keine belastbare Aussage aus einem Treffer.
- TTF225 ersetzt in Bull-Wochen das Altcoin-Ranking. Drei historische CoinMarketCap-Listen 22, 15 und 8 Tage vor Montag. Nur in allen drei Top 100 mit derselben ID und eindeutigem Ticker vertretene Altcoins nach den TTF195-Tagfiltern. Je Siebentagesperiode einfache Coin-Rendite minus BTC-Rendite. Größter positiver Zuwachs dieses Abstands bei aktuell positiver Coin-Rendite über BTC. Bei Gleichstand besserer aktueller Marktrang. Preisabgleich und BTC-Rückfall wie TTF195. Die Fünferkontrolle nutzt dieselbe Regel beschränkt auf ETH, SOL, XRP, ADA, BNB.
- TTF230 verzichtet auf den Wechsel von BTC in den TTF225-Altcoin, wenn dieser schon in der vorigen Signalwoche BTC schlug.
- TTF235 verwendet den TTF225-Kandidaten nur, wenn er vom Signalstichtag bis zum letzten Sonntag BTC geschlagen hat und unter dem höchsten der sieben Tagesschlüsse endet. Sonst übernimmt BTC den Anteil.
- TTF240 prüft Kosten, Ausführungsverzug, Konzentration und Kontrollrechnungen. Alle Signale sind vor der Auswertung der folgenden Wochen festgelegt.

## Ergebnisse

1000 USDT Spot, Cash unverzinst, Schlussverkauf enthalten. Erste Spalten mit 7 Basispunkten je Seite, danach 21 Basispunkte mit Modell-Open UTC oder späterer Ausführung. Kosten einschließlich modellierter Reibung. Rückgang nach täglichem Schluss. Historische Stundenpreise belegen keine reale Ausführung oder Orderbuchtiefe.

| Regel | Ende USDT | Rückgang | 21 bp | +1 h | +24 h | Ohne beste 3 Wochen |
|---|---:|---:|---:|---:|---:|---:|
| TTF135 | 3155,56 | −26,39 % | 2879,62 | 2873,00 | 2661,94 | 1690,04 |
| TTF215 | 3063,80 | −25,04 % | 2824,69 | 2736,70 | 2364,30 | 1697,91 |
| TTF220 | 3184,45 | −26,39 % | 2906,05 | 2900,64 | 2649,35 | 1705,52 |
| TTF195 | 589,13 | −48,17 % | 531,15 | 565,35 | 498,13 | 373,78 |
| TTF225 Top 100 | 1444,07 | −36,66 % | 1272,95 | 1294,82 | 1062,38 | 770,23 |
| TTF225 fünf | 2015,40 | −36,03 % | 1778,96 | 1885,14 | 1917,12 | 1144,25 |
| TTF230 | 1572,98 | −36,66 % | 1397,52 | 1409,71 | 1219,73 | 838,99 |
| TTF235 | 1631,41 | −26,65 % | 1490,50 | 1519,33 | 1260,59 | 1023,75 |

Ohne die besten Wochen oder ohne 2024 werden die entsprechenden Renditefaktoren nachträglich entfernt. Dies ist ein Konzentrationstest, keine Neusimulation.

## Früherkennung

In 84 Bull-Wochen ergaben sich 61 belegte Wechsel und 23 fehlende Binance-Preisanker. In diesen 23 Fällen blieb der Anteil in BTC. Kein Nachrücken. Ein Wechsel ist ein neuer ausgewählter Coin gegenüber der Vorwoche, auch nach einer Pause. 23 von 61 stiegen vom Montag-Open bis zum folgenden Montag-Open und schlugen BTC. Mittlere Bruttodifferenz −1,00 Prozentpunkte. Sieben waren schon Acht-Wochen-Spitzenreiter. Von den übrigen 54 erreichten neun innerhalb der nächsten vier Listen diesen Rang, davon vier mit positivem Vorsprung und Gewinn in der unmittelbaren Folgewoche. Wiederholte Coins sind möglich. Die spätere Rangfolge darf nur zur Diagnose dienen. Der Abstand von acht Tagen zwischen Signal und Einstieg begrenzt die Aussage über kurzfristige Beschleunigung.

## Reproduktion

Im Verzeichnis research/ttf240 mit Python 3.11+ laufen `python -m unittest` und `python audit240.py` ohne Kursarchive. Für den vollständigen Lauf die sechs Cubrik-Tagesdateien gemäß ../ttf30 in data/ bereitstellen. `python run240.py` lädt öffentliche CMC- und Binance-Vision-Archive über curl. Fehlende Spotpaare können 404 liefern. weekly.csv enthält Signale, Wochenrenditen und nachgelagerte Diagnosen. daily.csv enthält die Kurven bei 7 bp. results.json enthält Prüfsummen, Kosten, Jahreswerte und Konzentration.

Acht Tests. Acht TTF135/195-Kontrollen repliziert. Unabhängige Bisektion bestätigte TTF225 mit 1444,07 USDT und −36,66 %. Copilot #3892 bestätigte alle 61 Gewinnerklassifikationen. Claude-Auftrag #3891 separat.
