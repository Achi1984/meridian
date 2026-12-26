# MQ01–05 · Prüfung vom 26.12.2026

Isolierter Forschungsentwurf auf #2558, Protokoll #2565. Nie mergen oder aktivieren. Kein Kandidat erhält eine Freigabe. Die Vergangenheit war bekannt. Kein unabhängiger Zukunftstest. 2027 Europe/Vienna bleibt gesperrt.

## Was trägt den Gewinn?

| Kontomodell | Abschlüsse | Netto USDT | zusätzliche ausgewiesene Kosten | ohne besten | ohne drei beste positive |
|---|---:|---:|---:|---:|---:|
| ALGO 480 | 2 | 57,92 | 55,08 | 20,95 | – |
| ALGO 240 | 3 | 57,04 | 52,79 | 29,41 | 0 |
| ALGO 120 | 4 | 24,92 | 19,30 | 8,97 | −1,77 |
| ALGO 60 | 5 | 5,05 | −1,93 | −21,17 | −21,17 |
| BTC Short compound | 12 | 47,71 | 42,50 | 18,38 | −21,46 |
| BTC Short fixed | 12 | 47,57 | 42,48 | 17,82 | −21,08 |
| BTC Ausnahme compound | 10 | 24,77 | 20,58 | −3,78 | −20,55 |
| WLD | 18 | 11,51 | 6,81 | 5,70 | −5,87 |

Nur abgeschlossene Trades. Alle Stressspalten getrennt, unveränderte Mengen, keine Wiederanlage nach Streichung. BTC nur Zusatzgebühren, jeweils eine Fundinglücke, Ausnahme hat eine offene Position. WLD Gebühren und Slippage, ALGO Ein- und Ausstiegskosten. ALGO 14 Abschlüsse auf fünf verschiedenen Einstiegszeiten innerhalb von 14 Stunden. Beide 480er Einstiege auch bei 240. Der breitere Test #2322 ist ein anderer Markt und kein ALGO-Konto. Die Rechnung brutto minus Kosten minus bezahltes Funding stimmt in beiden Blöcken (608 und 1091 Trades, beide negativ).

WLD verwendet laut Regelwerk den nächsten Kerzenbeginn. Die Beobachtung des Signals lag in 18/18 Fällen später, Median 14,04 Minuten, Spanne 0,78 bis 35,41. Dies schränkt Ausführbarkeit ein, beweist kein Zukunftswissen im Kerzensignal. Erst ab Empfang verfügbare Quotes wären für eine echte Ausführungsprüfung nötig.

## MQ01 und MQ05

M13.44 aus #2558, 24 feste Konten mit je 1.000 USDT, A alphabetisch, G gleiche Beträge, U Umsatz. 0 steht für Dez. 2021 bis Dez. 2023, 1 für Jan. 2024 bis Nov. 2026. Nur Einstiegswochen, fehlende Signalwochen laut Quellenvertrag null. Netto und ohne fünf beste positive Wochen mit Decimal separat nachgerechnet. Drawdown, ohne zehn beste Trades und kombinierter Stress aus der Quelle übernommen. Kein erneuter Import der Rohkurse.

Alle zwölf Short-Konten nach Streichung der fünf besten Wochen negativ. Alle zwölf Long-Konten schon vorher negativ. G Short bei einfachen Kosten +94,13 und +92,06, ohne fünf Wochen −42,43 und −63,37. Chronologische Auswahl nach Wochen-Sharpe in der ersten Hälfte mit einer Woche Abstand ergibt spät für G in der zweiten Hälfte −96,59.

CSCV mit acht Abschnitten und 70 Aufteilungen, angrenzende Trainingswochen ausgeschlossen (120h Haltedauer). Kein Zurücksetzen des Kontozustands. Die Auswahl der besten Trainingsvariante lag bei Short 1× in 60/70 bzw. 66/70 Fällen höchstens am Testmedian. Bei drei Varianten enthält diese Definition Platz zwei und drei, Zufallsreferenz ohne Bindungen 2/3. Abhängige Aufteilungen, keine Signifikanz oder Wahrscheinlichkeit für künftige Verluste. DSR-Szenarien 3 und 100 mit derselben Varianz der drei Wochen-Sharpes pro Zelle. Weder effektive Versuchsanzahl noch unabhängige wöchentliche Marktbewertungen bekannt. Kein globaler Nachweis. Claude #2568 prüft die Formel, kein zweiter Rohdatenlauf. 48 Vergleiche, maximale absolute Abweichung unter 5e-11.

## MQ02 bis MQ04

- Lokales Register pro Lauf mit Parametern, Versionen, Fehlerstatus und Prüfsummen. Kein serverweiter Dienst. Die ersten beiden Einträge sind Entwicklungsläufe. Optionaler lokaler Import der 106 Einträge aus #2319 vom 23.12. einschließlich unvollständiger und überlappender Beobachtungen. 31 direkte Kostenabgleiche, zwei weitere mit 7 Basispunkten auf offene Marktwerte für die Schließung, 73 ohne vollständigen Vergleich. Keine Hochrechnung auf eine Zahl unabhängiger Strategien.
- [MQ03](execution.md) prüft 138 Beobachtungen. Keine belastbaren historischen Teilfüllungen.
- MQ04 teilt 1.000 USDT rechnerisch auf skalierte A/G/U-Konten auf. Statische Gewichte aus Zeitraum 0, separat je Richtung und Kosten. Minimumvarianz mit 50 % Schrumpfung zur Diagonalen. Spätes Short-Konto bei einfachen Kosten gleichgewichtet +78,62, inverse Volatilität +78,33, Minimumvarianz +77,09. Ohne fünf Wochen −45,69, −43,36, −35,89. Keine Rebalancierung, keine simulierte gemeinsame Margin, keine Prüfung der Skalierbarkeit oder eines gemeinsamen Drawdowns. Für ALGO und BTC fehlen vergleichbare lange Zeitreihen.

## Reproduktion

Im Verzeichnis scripts/mq vor dem Stichtag mit NumPy, pandas und SciPy. Versionen in runs.jsonl. Der Dateiabgleich bindet die neun Eingaben. Nur die optionale historische Rangliste wird separat lokal übergeben.

    python audit.py
    python -m unittest
    PYTHONPATH=../mq_reference python crosscheck.py
    python -m unittest discover -s ../mq_reference

Für die letzten zwei Befehle scripts/mq_reference aus d901e63751c12c33868ae0a7e7c4e6739034c3ed bereitstellen. Optional python audit.py /lokal/Meridian_Rangliste_2319.csv. Private Rangliste bleibt lokal. MQ03 separat wie in execution.md. Keine Fremdsoftware aus dem Post installiert, mathematische Prüfungen direkt implementiert.

### Herkunft der Auszüge

- ../m1821 auf a8814be5b97d6aeae3c5ccd71ee8febce3842fb1, paper.csv und results.csv aus scripts/edge auf f248003ec4441bb2dc5bd3af7ee2534b3ce41a3a.
- books und update sind geschlossene Buchungen von btc-compound-paper.json (Short), btc-hybrid-short-exception.json (exception) und wld-breakout-forward.json (baseline) auf 66cc99ad3c039d433d72b48191812b30ee8a120e und 1a9656e29d5c44e6e45ee77a4aebaf6e9f1a9887.
- ALGO exits aus events mit Quellcommits in algo_trades.json. state.json 120/240/480/60 vom 26.12. um 14:15 Wien auf 5863a58284261157901d4684471971fc3b70bf19, e738104d8951018b8df3490a3e32ad1c11d41e13, 9ec6798fd0219cffb86a95265ba6138bb05a9ff0~1 und 41434a78f9405608c39b3d6416419ff221fef8de.
- Maker state.json auf cceecf2988ca57eb5ed07a831891cae823ce7541 und maker136.json.engine auf c75dd633a37d432a1245d4aec880a7bca4b06cb7.
