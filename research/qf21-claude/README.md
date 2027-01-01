# QF29 · Gegenrechnung der 50:50-Mischung (#3283)

Nur historische Endstände und Wochen-Drawdown, unabhängig von #3269. Eingabe: [weeks.csv](https://github.com/Achi1984/meridian/blob/0530aeaad859ae3c219e273d9541d68688958142/research/ts151/ts41/weeks.csv) (SHA-256 im Skript geprüft). `python -I qf29.py PFAD/weeks.csv`.
Mischung je Woche 50:50 residual/raw, wöchentlich zurückgesetzt, keine Umschichtungskosten. Top-5-Entfall je Reihe (wie risk.py). Entwicklungsdaten, keine Freigabe.

| Reihe | Fall | Ende USD | max. Drawdown |
|---|---|---:|---:|
| Residual | net | 1.637,80 | −47,96 % |
| Roh | net | 1.183,31 | −65,64 % |
| **Mischung** | net | 1.466,74 | −56,78 % |
| Residual | stress | 1.321,55 | −52,72 % |
| Roh | stress | 938,65 | −68,99 % |
| **Mischung** | stress | 1.173,90 | −60,85 % |

Ohne die fünf besten Wochen (net): Residual 630,96 / −53,89 %, Roh 478,94 / −75,11 %, Mischung 637,31 / −62,08 %. Stress ohne Top 5: Residual 525,95 / −59,86 %, Roh 388,62 / −77,41 %, Mischung 524,65 / −65,56 %.
Die Einzelreihen stimmen mit TS41 und #3269 überein. Nicht enthalten: 10.000 Pfade, QF21–28, QF30.
