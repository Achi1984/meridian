# Ausführbarkeit M18.24 · historische Binance USD-M-Stichprobe

Je Zeitraum und Umsatzranggruppe wurden vor Auswertung die zehn gefilterten ungehedgten 1×-Buchungen mit dem kleinsten SHA-256 der dezimalen Signal-ID gewählt. Die geschichtete Stichprobe umfasst 80 Buchungen, davon neun mit späterem Ende der Kursreihe. Kein Zufallsersatz bei fehlenden Buchdaten. Kleine Teilgruppen, kein nach Häufigkeit im Konto gewichteter Mittelwert.

| Zeitraum | Ränge | Einstieg Umsatz Median USDT | Anteil Median % | Anteil max. % | Ausstieg Median % | Ausstieg max. % | Quotes n | Tiefe vorher n |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2021–23 | 31–50 | 66.453 | 0,064 | 0,153 | 0,053 | 0,207 | 2 | 1 |
| 2021–23 | 51–100 | 35.897 | 0,162 | 0,476 | 0,168 | 0,675 | 4 | 3 |
| 2021–23 | 101–150 | 20.771 | 0,225 | 1,111 | 0,194 | 0,311 | 2 | 2 |
| 2021–23 | 151–200 | 13.586 | 0,485 | 1,388 | 0,356 | 4,115 | 9 | 9 |
| 2024–26 | 31–50 | 51.342 | 0,070 | 0,364 | 0,039 | 0,773 | 0 | 10 |
| 2024–26 | 51–100 | 31.125 | 0,123 | 1,248 | 0,050 | 0,615 | 0 | 10 |
| 2024–26 | 101–150 | 27.983 | 0,219 | 4,305 | 0,069 | 0,747 | 0 | 10 |
| 2024–26 | 151–200 | 8.007 | 0,951 | 5,290 | 0,368 | 8,894 | 1 | 10 |

Alle historischen Eröffnungen zum Eintritt stimmen mit den ersten aggregierten Trades und den Minutenkerzen überein. Alle 80 Minutenöffnungen zum Schlussausstieg stimmen mit den normalisierten Pfaden überein. Die erste Transaktion lag 79-mal nach dem exakten UTC-Tageswechsel, im Median 3,388 Sekunden später. Der erste aggressive Verkauf lag im Median 3,909 Sekunden später. Nur 58 von 80 ersten aggregierten Verkaufsprints erreichten das geplante Nominal. Der Preisabstand zum ersten aggressiven Verkauf lag im Median bei null, im ungünstigsten Fall bei 19,76 Basispunkten. Diese Beobachtungen liefern keine eigene Ausführung oder messbaren eigenen Marktimpact.

Die Archive liefern 20 bookTicker-Dateien. Die erste beobachtete Aktualisierung fällt in 18 Fällen in die Eintrittsminute, nur einmal im späten Zeitraum. Der volle Spread betrug im Median 3,19 und höchstens 19,78 Basispunkte. Bei ASTR am 08.10.2023 und BNT am 13.12.2023 reichte das beste Geldgebot in diesem Moment für das modellierte Nominal nicht aus. Die Aktualisierungen folgten dem Sollzeitpunkt. Für 55 von 80 Fällen ist ein vorangehender Geldtiefen-Snapshot bis −1 % höchstens eine Minute alt. Seine Spanne enthält mehrere Preisstufen und begrenzt die Aussage über realisierbare Slippage. Spät betrug die mediane Tiefe in der Gruppe 151–200 rund 82.570 USDT gegenüber 421.096 USDT in 31–50.

## Interpretation und Reproduktion

share_pct ist das geplante Nominal relativ zum Gesamtumsatz der Einstiegsminute, share_sells_pct relativ zum aggressiven Verkaufsumsatz. exit_pct bewertet die Restmenge nach eventuellem Halbverkauf zum beobachteten Minuten-Open der Ausstiegsminute und teilt sie durch deren USDT-Umsatz. Keine Prüfung des Teilverkaufs selbst. Spätere Momentaufnahmen und Umsätze dienen nur der rückblickenden Ausführungsdiagnose. roll_bp und impact_bp sind die eingefrorenen Modellanteile je Seite aus M13.44, einschließlich der Verwendung von 100 USDT für den Impact. Der beobachtete Spread ist der volle Geld-Brief-Abstand. ticker_dt, first_dt, first_sell_dt und depth_dt messen Millisekunden ab Sollzeit, prior_ms das Alter vor Sollzeit.

Öffentliche [Binance USD-M-Tagesarchive](https://data.binance.vision/?prefix=data/futures/um/daily/) für klines/1m, aggTrades, bookTicker und bookDepth. Erneute Verzeichnisprüfung in den daily- und monthly-Präfixen ergab keine historische exchangeInfo-Reihe. Mindestnominal, Lotschritt, Handelssperren, Queue-Position und genaue Ausführung des eigenen Auftrags bleiben offen. SHA-256 bezieht sich bei HTTP 206 auf die angeforderten ersten 131.072 ZIP-Bytes. CSV-Reihenfolge bei Zeitgleichheit bleibt erhalten.

Nur bis zum Sperrdatum aus scripts/m1824 mit python micro.py und vorhandenen Eingaben ../v44/data, ../v44/events18.csv und ../m1823/ledger.csv ausführbar. Fehlende Archive bleiben leer. Keine Handelsregel oder Betriebsänderung.
