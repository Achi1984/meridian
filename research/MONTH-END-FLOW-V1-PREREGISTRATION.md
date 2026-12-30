# ME1 · Monatsende-Bot · Vorabregistrierung V1

Stand 30.12.2026. Reine Paper-Simulation ohne Orders oder Echtgeld. Christoph hat den Techniklauf im Januar und die Veröffentlichung des Zwischenstands auf `paper-dashboard-data` bestätigt. Für ME1 ist kein Registry-Eintrag nötig. Der geplante Lauf startet nach dem Merge auf `main`.

## These

Fonds mit fester Aktien-Anleihen-Quote und Anleihe-Indexfonds handeln zum Monatsende nach Kalender statt nach Preis. Quellen: Harvey, Mazzoleni, Melone, „The Unintended Consequences of Rebalancing“ (NBER 33554) und eigene Tests vom 27. und 30.12.2026.

## Regeln (eingefroren)

| Teil | Regel |
|---|---|
| TLT | 100 % long vom Schluss des sechstletzten bis zum letzten Handelstag des Monats |
| Rebalancing, Schwelle | Mittlere Abweichung eines 60/40-Depots (SPY/IEF) über 26 Bänder von 0 bis 2,5 %. Position = −Abweichung / 1,5 %, begrenzt auf ±1 |
| Rebalancing, Kalender | Abweichung seit Monatsende. Letzte fünf Handelstage: Gegenrichtung. Erster Handelstag: Richtung des Signals von vier Handelstagen vorher. Sonst 0 |
| Gewicht | Mittel aus Schwelle und Kalender. Positiv: SPY long, IEF short, gleicher Betrag |
| Kosten | Rebalancing 1 bp je Umsatz und Bein, TLT 2 bp je Seite, 4 % p.a. Zins an TLT-Tagen. Leihgebühren für Shorts sind nicht enthalten |

- **Buch A:** Umschichtung zum Schlusskurs, der auch das Signal liefert. Vergleichbar mit dem Backtest, real nur näherungsweise erreichbar.
- **Buch B:** Rebalancing erst zur nächsten Eröffnung. Das ist das umsetzbare Buch.

## Zeitplan

- 04.01. bis 01.02.2027: Techniklauf. Beobachtet, nie gewertet.
- Wertung: Einstiege ab Schluss des 01.02.2027. Der erste gewertete Tag ist der 02.02.2027.
- Zwischenprüfung 31.01.2028: nur Technik und Abbruchregel.
- Entscheidung 31.01.2029: Weiter nur, wenn Buch A und Buch B nach Kosten positiv sind und die Abbruchregel nicht gegriffen hat. Auch dann ist der Effekt nicht bewiesen: Bei einer Sharpe Ratio von 0,8 dauert t = 2 rund sechs Jahre.
- Abbruch: Rückgang von Buch A auf Tagesbasis ab 15 % (Backtest seit 2003: 11,3 %). Danach dauerhaft Position 0 in beiden Büchern.
- Regeländerungen nur als neue Version mit neuem Startdatum.

## Bekannte Ergebnisse bis 30.11.2026

Erträge sind Monatssummen, auf ein Jahr hochgerechnet, nach Kosten und Zins wie oben.

| | Buch A | Buch B |
|---|---|---|
| ab 2003 | +12,0 % | +7,6 % |
| größter Rückgang (täglich) | −11,3 % | −16,3 % |

- Nur Rebalancing, Buch A: +8,6 % seit 2003, aber +2,1 % ab 04.2023 (nach der Stichprobe der Studie, t = 0,92) und 2025/26 leicht negativ.
- Der Rebalancing-Test war einer von fünf vorab festgelegten Tests am 30.12.2026, der TLT-Test einer von acht am 27.12.2026. Die Kombination wurde erst nach den Einzelergebnissen gebildet.
- Die Tests nutzten alte Daten trotz der in #2105 vereinbarten Pause bis 15.02.2027, auf ausdrücklichen Auftrag von Christoph zur Strategierecherche.

## Technische Sicherungen

- Jede Zielposition wird vor der nächsten Eröffnung gespeichert und nie überschrieben. Gebucht wird nur aus gespeicherten Zielen.
- Verpasster Lauf: Position 0, sichtbar in `missed`. Gebuchte Tage sind endgültig. Nachträgliche Kursänderungen stehen in `revisions` und ändern keine Buchung.
- Fehlende oder veraltete Kurse, eine unvollständige Historie seit 2002 und ein unbekanntes Kalenderjahr stoppen den Lauf.
- Der Workflow prüft Pull Requests mit synthetischen Kursen. Nur der Zeitplan und der manuelle Start auf `main` lesen Marktdaten und schreiben `meridian-forward-month-end.json` in den Datenzweig. Eine zusätzliche Freigabedatei entfällt.

## Auslegung für das Review

Die bestehende Formel zählt vier Sitzungen vom Signalschluss zurück. Für den 01.02.2027 wird beim Schluss am 29.01. der Kalenderwert vom 25.01. verwendet. Buch B addiert die Übernachtrendite mit dem bisherigen Gewicht und die Tagesrendite mit dem neuen Gewicht. Fällt ein Lauf aus, bleibt bis zur Eröffnung die bisherige Übernachtkomponente in Buch B. Der Abbruch richtet sich nach dem Verlauf des gewerteten Buchs A vor der Rundung für die Anzeige.

Die unabhängige technische Prüfung steht in [ME1-REVIEW.md](ME1-REVIEW.md).
