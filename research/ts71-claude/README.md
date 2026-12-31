# TS77 · Kausale Gegenrechnung (#3303)

Eigenständiges stdlib-Programm `counter_calc.py`, Tests in `tests/`. Eingabe: `research/ts61/daily.csv.gz`
aus #3292 (Commit ebcc356fabcc8023e0045d1e49bb78a7d7af654f), per GitHub API gelesen, nicht eingecheckt.

    python3 counter_calc.py daily.csv.gz        # Ergebnis: ergebnis.txt
    python3 -m unittest discover -s tests

Annahmen: Start Kapital 1, davor Cash; Gewicht für Tag t aus den Renditen t−253..t−2 (n−1-Streuung);
Liquidation als Abzug auf die Wachstumsrate des letzten Tages; CAGR über (Ende−Start)+1 Kalendertage,
Start = Datum von Index 253. Nur RE134 und RE81, acht Fälle, keine weiteren Parameter.
