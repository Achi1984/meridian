## Nachträgliche Kontrolle der Datenabdeckung

Nur Fälle mit gemessener Tiefe, ohne Stopp. Das trennt fehlende Messungen von tatsächlich geringer Buchliquidität. Diese Zusatzanalyse dient der Einordnung und ändert die vorab festgelegte Entscheidung nicht.

| Zeitraum | n mit Messung | n über Schwelle | Netto alle gemessenen | Netto mit Filter | Differenz USDT |
|---|---:|---:|---:|---:|---:|
| bis 2023 | 72 | 70 | −8,07 | −15,92 | −7,85 |
| ab 2024 | 449 | 268 | 531,44 | 632,10 | +100,66 |
| Gesamt | 521 | 338 | 523,37 | 616,18 | +92,81 |

Der Filter verwirft in der frühen Periode nur zwei Fälle mit tatsächlich gemessener, niedriger Tiefe. Die Vergleichsbasis ist zu klein für eine belastbare Aussage zur Übertragbarkeit. Der positive Gesamteffekt entsteht in der späteren Periode. Reproduktion mit python sensitivity.py.
