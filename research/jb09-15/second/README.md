# JB11 | SPY im gemeinsamen Zeitraum
03.06.2024 bis 21.10.2025, 348 Sitzungen, 135.000 Minutenpaare, 5 Sitzungen Vorlauf. Vollständige reguläre US-Sitzungen inklusive der verkürzten Tage. Zeitstempel als Minutenanfang in New York interpretiert. Keine weiteren Anpassungen.

- TAQ ist die Erstquelle https://github.com/Aryan092/fds-indx-data/blob/master/indx_data/SPY_1min.csv als ../SPY1.csv.
- SPY2 kommt aus https://github.com/prsdro/spy/tree/main/spy_contents/spy mit allen 17 Monatsdateien von 2024_06_SPY_1M.csv bis 2025_10_SPY_1M.csv im Verzeichnis von compare.py. Die vorgelagerte Datenherkunft ist nicht unabhängig belegt. Keine historischen Quotes.
- Reproduktion aus diesem Ordner mit Python 3, pandas, numpy und python compare.py. Monatliche Dateien und TAQ sind nicht enthalten. source.sha256 bezieht sich auf die lokal eingelesenen Kopien mit normalisiertem letzten Zeilenende.

Beide Archive erzeugen separat alle Signale, Marken und Ausstiege nach denselben JB02-Regeln. In log.txt folgt auf das Kürzel jeweils die Tradezahl, Brutto, Netto, Netto bei doppelten Kosten, Netto ohne die fünf besten Trades und maximaler Rückgang in Prozent auf geschlossene Positionen. 1.000 USD pro Archiv, feste Obergrenze von 1.000 USD Nominalwert, 5 USD Stopprisiko vor Lücken und Kosten. Pauschal 1 Basispunkt pro Seite, keine Leihe. replay.csv enthält die Einzelgeschäfte.

touches.csv prüft separat alle TAQ-Ziel- und Stoppausstiege anhand der Hochs und Tiefs von SPY2 in exakt derselben Minute, unabhängig vom dortigen Handelsverlauf. confirmed prüft, ob die jeweilige Schwelle erreicht oder überschritten wurde, confirmed_1cent mit einem Cent Toleranz. Das ist eine Plausibilitätskontrolle und kein Beleg für handelbare Preise, Reihenfolge oder verfügbare Stückzahlen.
