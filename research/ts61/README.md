# TS61–69 · Ausführung und vergleichbares Risiko

Vorabregeln in [#3279](https://github.com/Achi1984/meridian/issues/3279), Stand 31.12.2026. Nur historische Diagnose auf #3278. Keine Suche nach besseren Parametern, keine Aktivierung.

## TS61–64 · Was war wann beobachtbar?

Bei allen 39 geschlossenen Modelltrades war der gebuchte Einstieg bei der protokollierten Beobachtung bereits vorbei. Alle 31 verschiedenen Einstiegskerzen stimmen mit dem OKX-Minuten-Open überein, bei WLD einschließlich modellierter 5 Basispunkte gegen die Handelsrichtung. Es fehlen jeweils zeitgleiche Gegenseite, Größe und Ausführungsbelege. Der Ausführungsgewinn bleibt unbekannt.

| Konto | Abschlüsse | Median Einstieg bis Protokoll | Median Preisabweichung beim Einstieg | beim Ausstieg |
|---|---:|---:|---:|---:|
| ALGO 120 | 9 | 26,93 min | +29,09 bp | −13,91 bp |
| ALGO 240 | 8 | 25,61 min | +10,05 bp | +2,12 bp |
| WLD Basis | 22 | 14,04 min | −15,05 bp | +10,88 bp |

Positive Werte sind ungünstiger. Vergleich des Modellpreises mit dem ersten Open einer vollen Minute nach Beobachtung, multipliziert mit Kauf-/Verkaufsrichtung. Die Mediane verschiedener Seiten lassen sich nicht zum Gewinn addieren. Die 74 unterschiedlichen bestätigten OKX-Minuten für 79 Ereignisse stehen in candles.json. Sie messen eine Preisdifferenz, keine realisierte Slippage. Gebühren, Funding und die mögliche Veränderung der Stop-Reihenfolge werden für diesen Vergleich nicht neu simuliert.

* ALGO aus ../ts51/data/events.json und snap.json. jobs.json enthält die beiden UTC-Logzeiten von Programmaufruf und Paper-Ausgabe aus GitHub Actions je Ereignis. Der spätere Wert dient als Näherung für die abgeschlossene Berechnung. Die individuelle Signalzeit ist unbekannt. Lauf unter https://github.com/Achi1984/meridian/actions/runs/RUN_ID/job/JOB_ID abrufbar, solange Logs verfügbar sind.
* WLD aus wld-breakout-forward.json, a9c0e71f8c696db7358b422ec8809a9393625434, accounts.baseline. Einstieg ab signal_observed_ms, Ausstieg ab exit_receipt_ms. exit_bar_ms bezeichnet den Kerzenanfang. Die offene Position bleibt separat. Das Zeitmaß ist mit ALGO nur eingeschränkt vergleichbar.
* legs.csv dokumentiert die Ereignisse. Eine fehlende Quote bleibt leer. first_quote verlangt einen extern belegten lückenlosen Strom mit Instrument, Börsen- und Empfangszeit, Geld-/Briefpreis sowie Mengen in Basiseinheiten. Erste zu dünne Quote bleibt ungeklärt. Selbst ausreichende Größe wäre kein Fill-Beleg. Copilot prüfte die Felder in #3282.

## TS65–67 · RE134 gegen RE81

RE81 stellt jährlich je ein Drittel SPY, QQQ und GLD her. Zwei Zeiträume (2015–2019 und 2020–November 2026), zwei Kostenstufen und zwei Ausführungszeitpunkte. Die acht Fälle teilen Daten. Claude #3281 prüfte separat CAGR × 5 / Volatilität. Die lineare Kennzahl bevorzugt RE134 in allen acht Fällen. Der Eingabeauszug stimmt mit den 16 Zeilen aus #2898 in ../ts51/data/scores.csv überein.

Die Tagesrechnung in risk.csv verwendet feste Anteile an den täglichen Nettorenditen, Rest in unverzinstem Cash, ohne Hebel und ohne zusätzliche Kosten des täglichen Gewichtsausgleichs. Gewicht = 5 % geteilt durch realisierte Volatilität des gesamten Fensters. Diese Information stand am Anfang nicht zur Verfügung. 8/8 höhere geometrische Jahresrendite, 6/8 kleinere maximale Rückgänge. In beiden frühen Stressfällen fiel RE134 stärker. Im späteren Basisfall bei erster Eröffnung ergeben sich 60,47 % bzw. 29,70 % investierter Anteil, 5,78 % bzw. 4,79 % CAGR und 6,15 % bzw. 7,23 % Rückgang. Die unskalierten Werte bleiben bei 9,59 % bzw. 15,91 % CAGR. Die ursprüngliche 12-%-Hürde für RE134 bleibt verfehlt. Keine isolierte Aussage über Timing oder zukünftige Rendite.

## TS68–69 · Überschneidung und neuer Zeitraum

Beide ALGO-Modelle teilen acht Einstiege und 17,25 Stunden. Bei geschlossenen Trades mit WLD bis zum Ende der Ausstiegskerze ergeben sich näherungsweise 7,5 Stunden zu dritt und maximal 2.100 USDT Einstiegsnominal (1.000 + 1.000 + 100). Unabhängige Konten, keine gemeinsame Risikoschätzung. Die offene WLD-Position ist ausgeschlossen.

forward.py akzeptiert pro Regelstand nur lückenlos belegte Siebentagesfenster ab 31.12.2026 07:14:09 UTC. Zum Prüfstand gibt es null vollständige neue Wochen und somit kein unabhängiges Ergebnis. Kein automatischer Sammler. TS70 zeigt diesen festen Stand in einem separaten iOS-PR.

## Wiederholung

Python 3.12 mit pandas und numpy. Im Ordner python -m unittest, python execution.py und python equal_risk.py. Die letzten beiden erzeugen legs.csv bzw. geben risk.csv auf stdout aus. Optional python minutes.py und python verify.py jeweils in neue Dateien umleiten, um candles.json bzw. reference.json über curl mit öffentlichen OKX history-candles abzugleichen. Fehlende Daten werden nicht ergänzt. Claude separat in ../ts61-claude mit python test_risikonormierung.py prüfen.

Zum Neuaufbau von daily.csv.gz in einer separaten Kopie von #2898 c28b9ca54ccaf4058395e75e0ddfefefc7154d4d unter research/re131140 historische Originaldateien nach re111120 bereitstellen, rates.csv aus re7680 und Coinbase/Yahoo wie in run101. Dort python /pfad/zu/reconstruct.py daily.csv ausführen und gzip -n -9 -c daily.csv verwenden. Geprüft wurden 286 Zielvorgaben und 144 Kennzahlen mit Toleranz 5,1e−8. Die entpackte Datei wird vor jeder Auswertung per SHA-256 geprüft.
