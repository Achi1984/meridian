# Sekunden nach CPI und Arbeitsmarkt · #2288

[Vorabregeln](https://github.com/Achi1984/meridian/issues/2288#issuecomment-7968769225) · [Szenarien](summary.csv) · [Kalender](calendar.csv) · [Einstiegssperre](filter.md)

**Kein belastbarer Handelsvorteil.** Historische Modellrechnung je 1.000 USDT Einsatz, kein Paper- oder Vorwärtsergebnis. Im primären Test (5 Sekunden plus 500 ms) ergeben sich folgende Mittelwerte je Trade in USDT. Doppelt belastet Gebühren und Zusatzslippage. Die letzte Spalte entfernt anschließend die fünf besten Trades des jeweiligen Abschnitts.

|Zeit|Markt|Trades|Netto|Doppelt|Doppelt ohne 5|
|---|---|---:|---:|---:|---:|
|2024–25|BTC|36|+0,04|−2,16|−4,05|
|2024–25|ETH|36|+1,02|−1,18|−3,25|
|2026|BTC|18|−1,07|−3,26|−5,73|
|2026|ETH|18|−0,29|−2,48|−6,07|

ETH bei 1 s + 500 ms ist auffällig (+2,61 / +1,90 netto), aber 2026 bei doppelten Kosten −0,29 und schon bei einfachen Kosten ohne fünf Gewinner −2,14. Ausgewählte Nebenanalyse, keine Bestätigung. Pro Richtung gibt es 2026 höchstens neun Beobachtungen. Die Mindestzahl von zehn wird verfehlt. Märkte, Verzögerungen und Teilgruppen teilen Termine. Nicht addieren.

## Abgrenzung

Die Richtung des CPI-Effekts war aus #2287 für dieselben Termine bereits bekannt. Trotz Vorabfestlegung vor dem Sekundenabruf ist dies keine unabhängige Bestätigung.

- Von 69 CPI/NFP-Terminen im Kalender 2024–26 bleiben 54 mit Signal. 14 neutral, 10.12.2026 ohne vollständige Kernrate. Dezember 2025 ohne monatlichen CPI-Vergleich fehlt wie in #2287. Daten bis 21.12.2026. Nur 08:30 New York. [ForexFactory-Export](https://github.com/amedrycki/ForexFactoryScraper/blob/708acbcf48840e70d9c904a1a1d547463a79133a/forex_factory_history.csv) SHA-256 bd1ae1c482d5c1af28693b30f338bda4fdcdb89b81909bf4ac1b73e86eeab9f5. Kalender mit makecal.py, Export und [Terminen aus #2287](https://github.com/Achi1984/meridian/pull/2287) als Argumenten erzeugt. Ergänzung 10.12. laut [BLS](https://www.bls.gov/news.release/archives/cpi_12102026.htm) und [Reuters](https://www.investing.com/news/economy-news/soft-inflation-report-does-little-to-reduce-inflation-concerns-5079646) ohne Handel.
- CPI und Kernrate m/m bzw. Stellen in Tausend, Stundenlohn m/m und invertierte Arbeitslosenquote. Summe der Vorzeichen Ist minus Konsens. Positiv short, negativ long. strict=0 umfasst alle Signale, strict=1 nur vollständige Gleichrichtung. Der Export belegt weder Erstveröffentlichung noch sekündlichen Eingang. Signal und Reaktionslatenzen sind hypothetisch.
- [Bybit-L2-Abruf](https://github.com/Achi1984/meridian/actions/runs/51178123350) und [Ergänzung](https://github.com/Achi1984/meridian/actions/runs/51179350527). Für sechs ETH-Tage wurden mehr als zehn Stufen geprüft. Tages-URL und SHA-256 des gelesenen DEFLATE-Präfixes stehen je Datensatz im Snapshot. Rekonstruktion ab Snapshot mit Updates nach u. Keine Fortschreibung bei erkannter Sequenzlücke bis zum nächsten Snapshot. Erster Buchstand nach oder zum Ziel anhand ts, maximal 1 s Wartezeit und maximal 1 s Abstand zum Vorgänger. Buchstände sind keine garantierten Fills.
- Einstieg nach delay Sekunden plus lag Millisekunden. Ausstieg nach 900 s plus lag ab Termin mit gleicher Basismenge. Marktorder über Gegenseite, Spread und Tiefe bereits in gross. Dazu 6 bp modellierte Gebühr und 5 bp Zusatzslippage je Seite auf tatsächlichen Umsatz. Kein ganzstündlicher Fundingwechsel zwischen 12:30 und 12:46 bzw. 13:30 und 13:46 UTC. Keine individuellen Gebühren, Losrundung oder gemessene Netzlaufzeit. ex5 je Kostenstufe separat, leere Werte bei höchstens fünf Trades. passes prüft nur einen Abschnitt. Beide müssten bestehen.
- Lokal im Studienordner mit Python 3.12 erst python -m unittest discover und sha256sum -c inputs.sha256, dann python report.py und sha256sum -c outputs.sha256. Für eine erneute Erhebung collect.py je einmal mit 0 bis 3 in einem sauberen Arbeitsordner mit calendar.csv starten und anschließend freeze.py ausführen. Die konservierten Auszüge enthalten je Seite bis mindestens 2.000 USDT oder das Ende der abgerufenen Tiefe. Für den Filter siehe filter.md. CI stellt ledger.csv bereit. Keine Betriebsänderungen.
