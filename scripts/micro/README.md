# ETH und die erste halbe Stunde nach der Wiedereröffnung

[Vorabplan](https://github.com/Achi1984/meridian/issues/2280#issuecomment-7965782764) vor Abruf neuer Minutenkurse. Bekannte ETH-Daten. Historische Exploration ohne Handelsfreigabe. Die Zeitfenster und Quellen überlappen. Ergebnisse niemals addieren.

## Ergebnis

Keine Regel erreicht die Mindestgröße und positiven Stress in beiden Perioden. Bereits vor Prüfung der Futures-Bewegung erfüllen nur 11 bzw. 6 der 104 bzw. 67 ETH-Wochenenden alle Bedingungen. Selbst bei vollständigen Daten wären also keine 10 Long und 10 Short je Abschnitt möglich.

NQ, BARS, Abschnitt 2025–26, Hauptgruppe. Mittel je simuliertem Trade in Basispunkten auf den Kontraktwert.

| Minuten | n | Gegenbewegung | Fortsetzung | Gegenbewegung doppelte Kosten |
|---|---:|---:|---:|---:|
| 1 | 1 | +48,57 | −49,76 | +47,98 |
| 5 | 1 | +24,44 | −25,63 | +23,85 |
| 15 | 3 | +35,40 | −36,58 | +34,81 |
| 30 | 2 | −4,87 | +3,70 | −5,45 |

1 und 5 Minuten beruhen allein auf dem 02.02.2025. Bei 15 Minuten kommen der 23.02. und 02.03.2025 dazu. Bei ES in BARS kein Treffer der Hauptgruppe. Das frühere ES-Archiv liefert bei 5, 15 und 30 Minuten nur den 15.05.2022. In der Hauptgruppe verbleibt nach Streichen der drei besten Trades pro Zelle kein Fall. Leere Felder sind keine Nullen.

Kontrolle mit allen ETH-Bewegungen ungleich null, NQ BARS 2025–26, Gegenbewegung nach 15 Minuten: 25 Trades, netto +1,39 bp, doppelt +0,85 bp, doppelt ohne die drei besten −6,60 bp. Alle Varianten stehen in [summary.csv](summary.csv). eligible zählt ETH-Kandidaten vor Datenprüfung, missing fehlende Minutenfenster darunter, n ausgeführte Simulationen.

## Datengrenzen

171 vorgegebene Sonntage aus #2279. eth.csv enthält die ETHUSDT-Teilmenge von source.json (SHA256 a06f4d5245ec1f9fed69783dd2d85544758bdbafde352f245c1ae240c9f24276) mit exakten OI-Zeitpunkten ab 2022. 2021 dient nur dem Volumenvorlauf, fehlender 25.04.2021 außerhalb des benötigten Vorlaufs. Keine Tagesdaten in der Simulation.

- [BARS](https://github.com/kfccolonel1/BARS/tree/b8f2d8ab36e44c289036ce093bf7c9f04073a7d9) kombiniert mehrere Anbieter. NQ 78 vollständige Fenster ab 30.06.2024, ES 44 ab 29.06.2025, jeweils bis 04.10.2026.
- [TGT](https://www.kaggle.com/datasets/tgtanalytics/nq-futures-1min-bar-2022-2025) NQ 100 Fenster 08.01.2023–23.11.2025. Erste Minute endet 18:01 ET. Zeitstempel um eine Minute zurückgesetzt. 51 Überlappungen mit BARS, davon 41 mit konstantem Abstand der Open-Werte über 92 Minuten. Preisniveau offenbar adjustiert, daher auch Basispunkte und Auslösungen unsicher. Nur Sensitivitätsanalyse.
- [HF](https://huggingface.co/datasets/Khanhpham1992/es-futures-1m) ES 27 vollständige Fenster 27.03.2022–14.07.2024. Unadjustierte Preise, identische instrument_id je Fenster. Lücken bleiben offen.

[audit.csv](audit.csv) vergleicht den alten Stand aus #2279 (legacy.csv) mit dem 18:00- und 18:10-Open. Nach 26.10.2025 entsprechen die Stundenwerte an 0/29 Sonntagen je Markt dem 18:00-Open und an 29/29 NQ bzw. 27/29 ES dem 18:10-Open. Tageswerte treffen jeweils 29/29 um 18:00. Keine pauschale Verschiebung der alten Reihe. Die frühere Lückenstudie muss separat neu gerechnet werden.

## Reproduktion

Befehle in [micro.yml](../../.github/workflows/micro.yml). Der Lauf prüft Eingabehashes, Unit-Tests, summary und audit. Artefakt enthält auch Einzelabrechnung, Quellenvergleich und Abdeckung. Die Simulation nutzt 18:00 New York, mindestens 10 bp gleichgerichtete Bewegung seit der Eröffnung, eine volle Minute Verzögerung und 60 Minuten Haltedauer. Kein Einstieg zum Signalkurs. Je Seite 2,50 USD plus zwei Ticks inklusive modellierter Spread- und Ausführungsverluste. Kein Orderbuchnachweis. Doppelte Kosten vor dem Entfernen der drei besten Stresswerte. Keine Änderungen an bestehenden Prozessen.
