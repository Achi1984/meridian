# M15.92–93 · Stoppausführung und Demo-Ergebnisse nach Kosten

25.12.2026 · Lead Claude (Chat) · [Vorabplan #2518](https://github.com/Achi1984/meridian/issues/2518). Messung und Auswertung, keine Handelsregel.

## M15.92 · Stopps sind billiger als angenommen
282 Stopps aller Signale von M15.70, gemessen an öffentlichen Binance-Einzelhandelsdaten. Abweichung vom Stoppkurs in Basispunkten, positiv = schlechter. [Tabelle](slippage.csv) · [Einzelfälle](stops.csv)

| Verzögerung | Median | Mittel | 95.-Perzentil | Schlechtester |
|---|---:|---:|---:|---:|
| 0,5 s | −1,2 | −0,4 | 31 | 646 |
| **2 s (Hauptfall)** | −1,1 | **7,8** | 67 | 654 |
| 10 s | −0,7 | 3,7 | 108 | 536 |
| 60 s | −7,9 | −0,8 | 170 | 747 |

**Vorab festgelegtes Kriterium erfüllt:** Das Mittel liegt mit 7,8 bp unter den 50 bp des Stresstests. Mit gemessener Ausführung bleibt M15.70 bei 3.181 statt 3.211 USDT, M15.71 bei 2.540 statt 2.565. Der Test mit +200 bp aus M15.89 ist damit eine Extremannahme, kein Erwartungswert.

Einzelne Ausreißer bleiben: fünf Stopps lagen über 450 bp daneben, alle 2025. Grenzen: Auslösung über den letzten Preis, Menge der offenen Position, eigene Marktwirkung und Ausfälle der Börse nicht enthalten.

## M15.93 · Demo-Konto nach Kosten
Das Demo-Konto bucht keine Gebühren und kein Funding. [Tabelle](demo_costs.csv), Stand 25.12.2026, virtuelles Geld.

| Agent | Trades | Gebucht | Nach Kosten |
|---|---:|---:|---|
| Aurum (Gold-CFD) | 2 | 1.548 | 1.468 bei 1 bp · 1.308 bei 3 bp · 1.148 bei 5 bp |
| D2 | 3 | −1.163 | −1.175 bei 5 bp · −1.179 bei 7 bp |
| Full Risk (pausiert) | 3 | 1.854 | 1.248 bei 5 bp · 1.006 bei 7 bp |
| MT | 9 | −47 | −53 bei 5 bp · −56 bei 7 bp |

**Korrektur 25.12.2026 (M16.02):** Das Demo-Konto füllt bereits zum Geld- und Briefkurs mit 2,3 bp Spread. Die Aurum-Spanne oben zieht ihn doppelt ab. Offen sind nur Provision und Finanzierung. Funding fehlt, bis das Dezemberarchiv im Januar erscheint. 17 Trades reichen für kein Urteil über die Strategien.

**Codex-Prüfung.** Die Füllung rechnet jetzt mit der Kontraktmenge statt fest mit 250 USDT. Das Mittel blieb bei 7,8 bp.

    python stops92.py TAGE raw1580.jsonl.gz stops.csv
    python run92.py TAGE raw1580.jsonl.gz
    python demo93.py
    python -m unittest test92
