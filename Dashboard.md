# V12.161–165 · Short im Walk-forward-Test

Binance USD-M · BTC, ICP und ETC zu gleichen Startanteilen. Vier getrennte 30-Tage-Tests mit je 1.000 USDT und vorherigen 120 Tagen zur Auswahl. Die Summe ist ohne Wiederanlage. Der Marktzeitraum ist aus früheren Untersuchungen bekannt. Das ist eine historische Simulation.

| Variante | Netto | Doppelte Kosten | Ohne 3 | Max. DD % | Kosten | Funding | Fills / Signale | Positive Fenster | t |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Kontrolle | -15.94 | -49.88 | -52.24 | 6.06 | 33.94 | +0.77 | 130/130 | 1/4 | -0.44 |
| Maker | -26.03 | -45.41 | -54.39 | 4.60 | 19.38 | +0.69 | 112/139 | 1/4 | -0.90 |
| Maker streng | -37.33 | -53.99 | -65.70 | 6.02 | 16.65 | +0.52 | 102/152 | 1/4 | -1.42 |
| Qualität | -11.94 | -25.80 | -28.34 | 2.54 | 13.86 | +0.38 | 64/64 | 1/4 | -0.77 |
| BTC-Phase | -26.30 | -48.42 | -53.25 | 5.57 | 22.12 | +0.51 | 78/78 | 1/4 | -0.98 |
| Ausstieg | -29.53 | -62.25 | -63.76 | 6.26 | 32.72 | +0.90 | 125/125 | 1/4 | -0.79 |
| Beide Filter + Ausstieg | -7.80 | -15.61 | -18.92 | 2.05 | 7.81 | +0.41 | 34/34 | 2/4 | -0.77 |
| Zusätzlich Maker streng | -6.65 | -9.52 | -17.19 | 1.68 | 2.87 | +0.12 | 23/38 | 1/4 | -0.67 |
| Long halten | -29.46 | -35.86 | -29.46 | 35.35 | 6.40 | -19.74 | – | 2/4 | -0.09 |
| Short halten | +16.67 | +10.27 | +16.67 | 43.45 | 6.40 | +19.74 | – | 2/4 | 0.05 |
| Auswahl | +0.00 | +0.00 | +0.00 | 0.00 | 0.00 | +0.00 | – | 0/4 | – |

## Auswahl vor jedem Test

Mindestens 30 geschlossene Trades und positiv netto, bei doppelten Handelskosten sowie ohne drei größte geschlossene Gewinner. Höchstes Stress-Netto gewinnt. Von den Maker-Szenarien ist nur die strenge Ausführung zugelassen. Keine qualifizierte Variante bedeutet Pause. Jeder Test beginnt ohne Positionen. Offene Positionen werden mit Ausstiegsreserve bewertet. Ohne 3 verändert die übrigen Positionen nicht.

| Von UTC | Bis exklusiv | Wahl | Netto | Kontrolle | Maker streng | Qualität | BTC-Phase | Ausstieg | Long halten |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-08-03 | 2026-09-02 | Pause | +0.00 | -23.32 | -24.12 | -9.87 | -11.84 | -22.17 | +160.40 |
| 2026-09-02 | 2026-10-02 | Pause | +0.00 | -17.72 | -15.46 | -7.32 | -17.33 | -24.05 | +207.42 |
| 2026-10-02 | 2026-11-01 | Pause | +0.00 | -13.59 | -18.01 | -4.27 | -17.31 | -10.46 | -178.53 |
| 2026-11-01 | 2026-12-01 | Pause | +0.00 | +38.69 | +20.25 | +9.51 | +20.18 | +27.15 | -218.75 |

## Maker je Markt und Fenster

Aufträge, die verfallen, bleiben ohne Ertrag. Werte je Markt auf 1.000 USDT normiert. Differenzen enthalten auch spätere Änderungen der Positionsbelegung.

| Start | Markt | Signale streng | Platziert | Ausgeführt | Netto streng | Netto Taker |
|---|---|---:|---:|---:|---:|---:|
| 2026-08-03 | BTC | 12 | 12 | 7 | -21.04 | -8.52 |
| 2026-08-03 | ICP | 8 | 8 | 4 | -9.05 | -12.51 |
| 2026-08-03 | ETC | 13 | 13 | 10 | -42.25 | -48.93 |
| 2026-09-02 | BTC | 17 | 17 | 9 | -30.83 | -22.51 |
| 2026-09-02 | ICP | 11 | 11 | 10 | +2.04 | -7.16 |
| 2026-09-02 | ETC | 8 | 8 | 7 | -17.58 | -23.51 |
| 2026-10-02 | BTC | 20 | 20 | 10 | -35.46 | -20.00 |
| 2026-10-02 | ICP | 14 | 14 | 12 | +3.94 | -6.39 |
| 2026-10-02 | ETC | 15 | 15 | 11 | -22.50 | -14.39 |
| 2026-11-01 | BTC | 11 | 11 | 6 | +31.55 | +6.83 |
| 2026-11-01 | ICP | 13 | 13 | 10 | +42.54 | +62.82 |
| 2026-11-01 | ETC | 10 | 10 | 6 | -13.33 | +46.42 |

## Gegenprüfung

Acht vorab festgelegte Signal- und Ausführungsvarianten plus zwei Haltevergleiche und Auswahl mit Pause. Gebühren sind Modellannahmen. Alle Kontrollen werden je Fenster gegen V12.159 abgeglichen.
Rechnerische Vorauswahl · keine Variante. Zusätzlich zu den Auswahlkriterien sind t > 3 auf täglichen Nettoänderungen mit Newey-West-Korrektur (5 Verzögerungen), mehr Netto als beide Haltevarianten sowie kleinerer Rückgang als beim Long-Halten erforderlich. Explorativ, keine Korrektur für frühere Versuche und keine automatische Freigabe.

## Regeln und Grenzen

- Gebühren und Slippage je Taker-Seite 5 + 3 Basispunkte. Maker-Einstieg 2 + 0. Funding zum Eröffnungskurs mit historischer Rate. Halten bildet Long- und Short-Perpetuals mit 8 Basispunkten je Seite ab.
- Maker-Limit 5 Basispunkte über dem letzten Schluss, oberhalb der Eröffnung und unter dem Stopp. Erstes 15-Minuten-Hoch muss das Limit überschreiten, streng um weitere 5 Basispunkte. Stopptreffer nach Überschreitung zählen auch im strengen Szenario. Keine Messung realer Warteschlangen, Teilfüllungen oder Tickgrößen. Ausführungsquoten sind Modellwerte.
- Qualität verlangt eine rote Stunde mit Schluss im unteren Drittel und Volumen mindestens auf Höhe des Medians der 24 vorangegangenen Stunden.
- BTC-Filter für ICP und ETC. Zwei aufeinanderfolgende Messungen bestätigen jede Phase. Zugelassen sind freier Fall (6 h höchstens −4 %) oder ruhiger Abwärtstrend (24 h höchstens −1 %, realisierte Volatilität unter 4 %). BTC selbst bleibt beim Phasenfilter unverändert.
- Ab einem Nettogewinn in Höhe des Anfangsrisikos zieht die Ausstiegsvariante den Stopp mit vier statt drei ATR(22) nach. Der bestehende Stopp bleibt Untergrenze für den Schutz.

[Alle Versuche und Quellen](report.json) · [BTC-Phasen je Stunde](moods.csv)
