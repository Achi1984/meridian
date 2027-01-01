# MT · unabhängiger Zeittest und Kostenprüfung (#3441)

Geprüft: `scripts/backtest/mt_history.py` und `mtrend_forward.target_weights` auf Stand `15feb1c`.
Die Referenz `5255565d…` ist im Klon nicht vorhanden (`git cat-file` schlägt fehl). Der Befund gilt für den Stand auf main. Der Code wurde nicht geändert, es gibt keine neue Regel.

## Zeitfolge: kein Look-ahead gefunden
- `mt_history.py:41-59`: Tagesrendite wird mit den Vortagesgewichten gebucht, danach werden aus `raw.loc[:d]` neue Gewichte berechnet (`mtrend_forward.py:46`). Sie wirken erst ab dem Folgetag. Test `test_zeitfolge_keine_zukunft`: Kursänderung nach T lässt die Kurve bis T identisch.
- Kleinigkeit: Krypto-Tagesschluss (24:00 UTC) und US-Schluss sind nicht gleichzeitig. Das ist unkritisch.

## Kosten: eher zu optimistisch
1. `mt_history.py:58` rechnet 12 bp je Einheit Umschlag, einheitlich für Krypto, Futures und ETFs. `cost_mult=2` ist der einzige Stresstest.
2. Die Gewichte gelten täglich konstant (`:44`), also wird stillschweigend täglich nachgezogen. Drift innerhalb der Woche kostet nichts (`test_keine_kosten_fuer_drift_innerhalb_der_woche`). Reale Kosten liegen damit höher.
3. Keine Finanzierung: Shorts, Perp-Funding und Leihe fehlen. Gewichte bis 0,5 je Markt und Brutto bis 2,0 machen das relevant.
4. Erstes Rebalancing kostet korrekt Σ|w|·COST (`test_kosten_erstes_rebalancing`).

## Instrumentenwechsel
- `GC=F`, `SI=F`, `CL=F` sind fortlaufende Front-Monats-Futures. `auto_adjust` glättet Rollsprünge nicht. Sie erscheinen als Rendite, Rollkosten und Contango fehlen.
- `CL=F` am 20.04.2020 (−37,63): `mt_history.py:45` verlangt `prev > 0`. Der Absturz wird verbucht, die Erholung am Folgetag fällt aus (`test_instrumentenwechsel_negativer_preis`). Das ist eine einseitige Verzerrung.
- Das Universum wächst mit der Historie (SOL ab 2020, ETH ab 2017). Markt mit weniger als 300 Kursen hat Gewicht 0 (`mtrend_forward.py:48`), das Zielgewicht wird nicht umverteilt. Das ist vertretbar, aber es ändert den Risikoeinsatz über die Zeit.
- `TRACK_CUT` ist `None`, bis `main()` es setzt. `simulate(track=True)` davor wirft TypeError. T1 und T2 teilen den Schnitttag. Beide Punkte sind harmlos.

## Bewertung
MT-H ist mit den 12 bp plausibel gegen Zeitfehler, aber optimistisch bei Kosten und Futures-Daten. Die Zahlen bleiben „nur Info“. Die Entscheidung liegt beim Forward-Test am 16.06.2027. Eine Korrektur wäre eine neue Regel und braucht Christophs Freigabe.

## Test
`python3 research/mt-3441-claude/test_mt_history_synthetic.py` (pandas, numpy). yfinance wird durch einen Stub ersetzt, der bei Aufruf scheitert. 6 Tests, synthetische Daten, kein Netz.
