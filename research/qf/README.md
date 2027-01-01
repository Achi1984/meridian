# QF01–19 · Risiko von Residual Momentum

[Festlegung #3261](https://github.com/Achi1984/meridian/issues/3261) · Entwicklungsdaten, keine Freigabe.
Aus diesem Ordner mit Python 3.11+, NumPy und SciPy ausführen.

    python -B -m unittest
    python -B report.py > /tmp/qf-result.json
    diff report.json /tmp/qf-result.json

Die Eingabe ist die unveränderte [Wochenreihe aus TS41](https://github.com/Achi1984/meridian/blob/0530aeaad859ae3c219e273d9541d68688958142/research/ts151/ts41/weeks.csv).
SHA-256, 53 Wochen ab 02.01.2024, zwei Modelle und Kostenidentität werden geprüft.
Die mittlere Abrechnung enthält geschätzte Zwangsabrechnungen. 6 bp Gebühr und 5 bp Slippage je Seite auf Umsatz plus Funding. Stress übernimmt TS41 direkt und verdoppelt Kosten und positive Netto-Fundingzahlungen je Position und Woche. Keine neue Handelsregel oder Optimierung.

| Residual Momentum | Ende aus 1.000 USD | P(Mittelwert > 0) | Verlust nach 52 Wochen im Bootstrap | 95. Perzentil des maximalen Rückgangs |
|---|---:|---:|---:|---:|
| Netto | 1.637,80 | 85,32 % | 23,15 % | 58,90 % |
| Kostenstress | 1.321,55 | 77,01 % | 34,16 % | 64,27 % |
| Ohne Top 5 | 630,96 | 23,43 % | 88,71 % | 72,36 % |

QF04–06 vergleichen den empirischen mit einem bayesianisch geschätzten Wochenmittel und aktualisieren alle vier Wochen. Der Prior steht in risk.py. Die Normalannahme mit unabhängigen Wochen ist vereinfachend. P(Mittelwert > 0) beschreibt weder eine Trefferquote noch den Vorsprung gegenüber Rohmomentum.
QF07–09 ziehen 10.000 Pfade zu je 52 Wochen aus zirkulären Blöcken mit mittlerer Länge vier. Die längste Verlustserie wird pro Pfad gemessen und dann gemittelt. Wochenendstände erfassen keine unterwöchigen Marginereignisse. Wiederverwendung kurzer Historie erzeugt keine unabhängigen Jahre. Entfernen der besten fünf Wochen verkürzt die Stichprobe und verbindet Lücken. Die sechs Endstände entsprechen TS41. Rohmomentum und alle Kontrollwerte stehen in report.json.

QF01–03 testen zwei feste Volatilitätszustände, kausale Filterung und Dichteprognose gegen eine konstante Mischung. Niedrigerer negativer Log-Score ist besser. QF10–18 siehe models.py. Nur synthetische Tagesdaten für diese Module, da die Wochenreihe keine synchronen täglichen Asset- und Marktrenditen enthält. Tagesschlusswerte dienen frühestens dem nächsten Tag. Keine automatische Kombination. QF19 siehe #3262 und #3263. QF20 wird auf dem separaten iOS-Zweig geführt.
