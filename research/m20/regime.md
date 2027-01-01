# M20.11–20 · Regime und unabhängige Kontrolle

Festlegung in [#2925](https://github.com/Achi1984/meridian/issues/2925). Nur offline bis 30.11.2026 UTC.

- 11/12 – signals nutzt für Tag D die letzten 200 Kalendertage bis D−1. BTC über 102 % des Mittels zählt als bullisch, unter 98 % als bärisch. Die Grenzen zählen zur Seitwärtsphase.
- 13/14 – group trennt M19.183 und ALGO nach Verkaufstag. Die historischen Dateien haben keine verknüpften BTC-Schlusskurse. Daher bleibt phase unbekannt. Für die spätere Prüfung von Einstiegen werden zusätzlich die Einstiegszeiten und die Wertentwicklung offener Positionen benötigt.
- 15/16 – Ausgangsgewicht 100 %, pro Tag höchstens 25 Prozentpunkte in Richtung 100/50/25 % für bullisch/seitwärts/bärisch. Dies ist eine feste Modellannahme. Keine Optimierung.
- 17/18 – Optionale Marktbreite, BTC-Dominanz sowie gleichzeitige Verluste von SPY und QQQ sind getrennte Diagnosemerkmale. Nur Angaben vom Vortag mit Verfügbarkeitszeit vor D 00:00 UTC. Wochenenden und fehlende Meldungen bleiben leer. Historische Veröffentlichungsstände fehlen.
- 19 – Separate Obergrenze für die Gewichtung bei 10 % Volatilitätsziel auf 63 BTC-Tagesrenditen, Stichprobenstreuung mit 365 Tagen annualisiert. Kein Hebel.
- 20 – Unabhängige Nachrechnung der realisierten Summen mit Dezimalarithmetik und ISO-Wochen sowie separater Gleitkommakontrolle. Eine unabhängige Modellprüfung und die historische Anwendung der Risikoregeln stehen noch aus.

## Reproduktion

Die vier in regime_control.csv genannten Dateien aus [#2783](https://github.com/Achi1984/meridian/tree/79f79776782610a80e74b5300d5ad0e0cfb3dfdc/scripts/m19100) im selben Eingabeordner ablegen.

```sh
python -m unittest test_regime
python regime.py EINGABEORDNER | diff -u regime_control.csv -
```

Early umfasst 2022–23, OKX 2024 bis November 2026. Netto in USDT aus dem jeweiligen Modell inklusive Kosten von 7 bzw. 14 Basispunkten je Seite. Je Kostenstufe 550 Abschlüsse. Bei 14 Basispunkten fallen im frühen Zeitraum nach Abzug der fünf besten Einzelabschlüsse beide Modelle unter null. Die Rechnung verwendet bereits modellierte PnL. Sie belegt weder tatsächliche Fills noch einen Nutzen der neuen Risikoregeln.
