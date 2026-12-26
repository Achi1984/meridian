# RE21–25 · Zwei Ansätze zur Rückkehr zum Mittelwert

Die öffentlichen Vorbilder beschreiben die Grundideen. Instrumente, Fristen, Schwellen, Handelszeiten und Kosten für diesen Test wurden vor der Auswertung festgelegt. Es handelt sich um eigenständige Simulationen ohne Optimierung oder externe Bot-Ausführungen.

- [QuantConnect, Pairs Trading With Country ETFs](https://www.quantconnect.com/research/15299/pairs-trading-with-country-etfs/) beschreibt das Handeln relativer Abweichungen. Wir verwenden das BTC/ETH-Verhältnis. Dafür wird der Logarithmus des Preisverhältnisses am letzten Tagesschluss gegen die **vorangegangenen** 30 täglichen Log-Verhältnisse standardisiert. Bei z unter −2 kaufen wir BTC und verkaufen ETH short, bei z über +2 umgekehrt. Beide USDT-Perpetuals haben beim Einstieg denselben Nominalwert. Der Ausstieg erfolgt bei Erreichen oder Überschreiten des gleitenden Mittels in Gegenrichtung. Weder dauerhafte Dollargleichheit noch stabile Kointegration sind vorausgesetzt oder nachgewiesen.
- [StockCharts, Bollinger Bands](https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-overlays/bollinger-bands) erläutert die Bänder und die Grenzen von Handelssignalen. Je ein separater BTC- und ETH-Spotlauf kauft beim Schluss unter dem unteren Band. Das Band liegt zwei Standardabweichungen unter dem einfachen Mittel der letzten 20 Tagesschlüsse einschließlich des Signaltages. Verkauf ab dem Mittelwert. Beide Ansätze verwenden die Populationsstandardabweichung.

## Ausführung und Messung

Jedes Zeitfenster startet ohne Position mit 1.000 USDT. Frühere Schlusskurse dienen nur dem Vorlauf. Die Entscheidungen erfolgen um 00:00 UTC ab 29.01.2022 bis 31.12.2023 sowie ab 29.01.2024 bis 30.11.2026. Abrechnung jeweils zum nächsten 00:15-Open, spätestens nach zehn Tagen oder zum letzten 23:45-Open des Fensters. Kein Wiedereinstieg am selben Entscheidungstag. Nur das jüngere Paarfenster brauchte eine Schlussliquidation. Das Gesamtnominal beim Einstieg einschließlich der Einstiegsgebühr liegt höchstens beim kleineren Wert aus realisiertem Kapital und 1.000 USDT. Pro Kauf und Verkauf fallen 7 bzw. 14 Basispunkte auf den jeweiligen Umsatz an.

[Binance USD-M](https://data.binance.vision/?prefix=data/futures/um/monthly/) liefert 238 per SHA-256 geprüfte Monatsarchive. Je Symbol liegen 175.296 Viertelstundenkurse von Dezember 2021 bis November 2026 und 5.385 historische Funding-Raten ab Januar 2022 vor. Für Funding nach Einstieg bis einschließlich Ausstieg dient der Perpetual-Open zum Abrechnungszeitpunkt als Näherung für den Markpreis. Positive Sätze belasten Long und begünstigen Short. Spotkurse kommen aus panel205. Die Kursannahmen enthalten keine gemessenen Spreads, Orderbuchtiefe, Teilfüllungen, Margin-Liquidationen oder Losrundung.

Netto entspricht Brutto abzüglich Gebühren zuzüglich Funding. Beide Beine zählen als ein Geschäft. Der maximale prozentuale Rückgang bezieht sich ausschließlich auf realisiertes Kapital bei Ausstiegen. Zwischenzeitliche Verluste können höher liegen. Ex5 entfernt die fünf besten ISO-Ausstiegswochen in UTC je Lauf ohne erneute Positionsberechnung.

## Befund

Bei 14 Basispunkten pro Seite lag das Paar früh bei −131 und später bei −116 USDT netto. Im jüngeren Fenster verbrauchten Gebühren von 121 USDT den Bruttogewinn von 5 USDT vollständig. BTC-Spot erzielte im jüngeren Fenster +83 USDT, nach Herausnahme der fünf besten Wochen blieben −349 USDT. ETH-Spot verlor in beiden Fenstern. Alle zwölf Ex5-Ergebnisse waren negativ. Eine robuste zusätzliche Gewinnquelle lässt sich daraus nicht ableiten.

## Reproduktion

Im Arbeitsverzeichnis mit den Meridian-Modulen ausführen. Die Beschaffung ist bei vorhandenem Cache entbehrlich. Der Zeitwächter history.guard bleibt aktiv.

```bash
python -c 'import panel205, external210; panel205.acquire(); external210.acquire()'
python -m unittest test_external210
python external210.py /tmp
```
