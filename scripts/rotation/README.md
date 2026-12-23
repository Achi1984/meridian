# Kapitalrotation zwischen BTC, ETH, SOL und XRP

[Vorabplan #2302](https://github.com/Achi1984/meridian/issues/2302) · [Ergebnisse](summary.csv) · [Quellenvergleich](compare.csv) · [Einzelmerkmale](effects.csv) · [Ausschlüsse](gaps.csv)

**Kein Kandidat erfüllt die Hürde.** Für den Marktanteil von CoinMarketCap sind 7 von 32 Gruppen netto positiv, 3 bei doppelten Ausführungskosten und 2 ohne fünf beste Trades. Kombiniert bleibt keine positiv. Auch die alternative Dominanzmessung und die ungefilterten Referenzen scheitern durchgehend am kombinierten Test. Zehn der 32 Hauptgruppen haben weniger als 30 Trades.

## Befunde

- SOL Long an US-Terminen ab 2024 mit 23 Trades, 1.000 USDT Einsatz, im Mittel +5,46 netto gegenüber −0,14 ungefiltert. Realisierter DD 17,90 gegenüber 126,05 USDT. Doppelte Ausführungskosten +3,45 je Trade, ohne fünf beste +0,07, kombiniert −1,93. Mit Binance-Index 20 Trades, +3,74 netto und −3,26 kombiniert. Die frühe Hauptgruppe bringt nur +0,03 netto.
- XRP Short an übrigen Tagen erzielt in beiden Blöcken kleine positive Mittel (+0,97 und +0,30), bei doppelten Kosten −1,03 und −1,70. Der spätere realisierte DD von 349,94 USDT übersteigt den Gesamtertrag von 120,23 USDT.
- Gleiches Zeitraster, verschiedene Messgrößen. CMC misst den BTC-Anteil an der Marktkapitalisierung. Der BTCDOMUSDT-Perpetual ist ein relativer Kursindikator mit anderer Zusammensetzung und Basisrisiko. Bei 1.196 der 7.262 auswertbaren Markt-Tage unterscheiden sich die Änderungsrichtungen einschließlich Gleichständen. 338 Long- und 400 Short-Entscheidungen wechseln. Die Markt-Tage sind nicht unabhängig.
- Deskriptiv ist der mittlere Nettoertrag mit passender Funding-Stimme in 26 von 32 Gruppen höher als ohne, bei Dominanz in 24, ETH/BTC 20, Stablecoins 18, relativer Stärke und OI jeweils 16. Funding ist selbst Teil der Abrechnung. Die Gruppen überlappen, die Faktoren hängen zusammen und eine höhere Rendite kann weiterhin negativ sein. Keine kausale Attribution, keine nachträgliche Auswahl.

## Festgelegte Methode

01.12.2021 bis 30.11.2026 UTC, Einstiege bis 29.11. um 20:05, Ausstieg am Folgetag um 02:05. early bis Ende 2023, late ab 2024 nach Einstiegstag. Event entspricht den 156 unterschiedlichen CPI-, NFP- und Fed-Zinstagen im [Kalender](calendar.csv) aus #2287 im Testbereich. Übrige Tage können andere Meldungen enthalten. Die Einteilung ist eine Auswertung nach Datum, kein Signal auf Basis veröffentlichter Zahlen. Kein Handel direkt zum Nachrichtenzeitpunkt. Feste Auswahl von zwei Altcoins mit Überlebensbias. Bereits teilweise bekannte Historie, kein unabhängiger Nachweis. **01.01.–31.12.2027 bleibt für einen einmaligen unabhängigen Test reserviert**, keine Abfrage von Ergebnissen, kein Auftrag oder automatischer Start.

Alle sechs Merkmale müssen verfügbar sein. ledger.csv kodiert die Stimmen als sechs Bits in folgender Reihenfolge. Ab vier Stimmen je Richtung ein simulierter Trade, Referenz all jeder auswertbare Tag. Long und Short sind getrennte Versuche. Keine Addition über Varianten, Konten oder Blöcke.

1. share = BTC-Dominanz über sieben Tage gestiegen für BTC Long, gefallen für ETH, SOL und XRP Long. proxy ersetzt nur diese Stimme. Beobachtungen D−2 und D−9 00:00 UTC.
2. ETH/BTC über sieben Tage gestiegen für ETH und Altcoins, gefallen für BTC. Binance USD-M Open 20:00 UTC gegen sieben Tage vorher.
3. Eigene Siebentagesrendite über dem arithmetischen Mittel der drei anderen zum gleichen Zeitpunkt.
4. DefiLlama Stablecoin-Marktkapitalisierung in USD über sieben Tage gestiegen (Summe totalCirculatingUSD, gleiche Stichtage wie Dominanz).
5. Eigenes Open Interest in Kontrakten 19:45 UTC gegenüber Vortag gestiegen.
6. Letztes Funding vor 20:00 UTC nicht positiv.

Short invertiert außer OI. Gleichstände geben nur bei Funding eine Stimme. Siebentagesbewegungen sind Indizien für relative Bewertung, keine gemessenen Geldflüsse. Historische Zeitstempel garantieren keine damalige Zustellzeit oder Revisionsfreiheit.

Fix 1.000 USDT ohne Hebel oder Wiederanlage, pro Seite je 5 bp Gebühr und 5 bp Spread/Slippage auf Umsatz. Brutto minus Kosten minus vorzeichenbehaftetes Funding zum Markpreis bei Abrechnung, auch mehrere Abrechnungen pro Trade. Kostentest verdoppelt Gebühren und Preisnachteil bei unverändertem Funding. net und double Mittel je Trade, total je Ergebniszeile, dd maximaler realisierter Rückgang in USDT, kein Intraday-Risiko. ex5 und double_ex5 entfernen die besten fünf getrennt je Kostenstufe. Hürde in beiden Zeitblöcken und beiden Quellen mindestens 30 Trades, positives Netto und kombiniertes Stressmittel, höheres Gesamtnetto und höchstens gleicher DD als ungefiltert.

## Daten und Reproduktion

[Monatsarchive, OI und Kontext](https://github.com/Achi1984/meridian/actions/runs/51329162985) · [Ergänzung aus Tagesarchiven](https://github.com/Achi1984/meridian/actions/runs/51329784005). Binance USD-M, CoinMarketCap und DefiLlama. Aus 7.300 Markt-Tagen 38 ausgeschlossen (erster Grund je Zeile): 16 wegen CMC, 13 OI, 8 gemeinsame Referenzkurse, eine unklare SOL-Fundingfolge am 09.11.2022. Keine Interpolation. Gleiches vollständiges Sample für alle Referenzen, daher potenzielle Verzerrung durch Ausschlüsse. 624 Markt-Tage mit Termin, 6.638 übrige. Die CSV-Teile enthalten die eingefrorenen Beobachtungen mit Vorlauf. Die Tests benötigen nur Python.

```sh
cat part*.csv > daily.csv
sha256sum -c inputs.sha256
python -m unittest discover -v
python study.py
sha256sum -c outputs.sha256
```

Zum Neuaufbau in einer separaten Kopie alle sieben Artefakte entpacken und python prepare.py ausführen. Alternativ collect.py nacheinander mit context, BTCDOMUSDT, BTCUSDT, ETHUSDT, SOLUSDT, XRPUSDT als Argument ausführen, anschließend recover.py und prepare.py. Tagesarchive ergänzen nur exakt gleiche Zeitpunkte aus missing.csv. Neuere Quelldaten können abweichen. Die CI erstellt das vollständige Journal als Artefakt.
