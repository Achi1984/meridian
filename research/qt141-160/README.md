# QT141–160 · Wie viel bleibt bei gleichem Risikoziel?

[Vorabregeln #3512](https://github.com/Achi1984/meridian/issues/3512) · [QT121–140](../qt121-140/README.md) · [QT101–120](../qt101-120/README.md)

**RE134 liegt im jüngeren Basisfall leicht vor RE81. Die höheren Kosten kehren den Medianvorteil um.** Bei der gemeinsamen Kelly-Rechnung mit Residual Momentum fällt der Verlust mit reduziertem Einsatz geringer aus. Alle vier Szenarien enden unter dem Startkapital. Bestehende Modellreihen dienen der Diagnose. Keine neuen Orders oder Kontoänderungen.

## QT141–145 · RE134 gegen RE81

Je Modell 1.000 USD, monatliche Anpassung auf 5 % annualisierte Zielvolatilität. Die Quote ergibt sich aus dem Ziel geteilt durch die Standardabweichung der vorherigen 63 Tagesrenditen mal Wurzel aus 252 im Nenner. Die Obergrenze ist 100 %. Der erste Schlusskurs des Monats führt das Ziel vom vorangegangenen Schluss aus. Unverzinste Restkasse. Die TS61-Reihen enthalten interne Kosten. Auf den zusätzlichen Umsatz einschließlich Kauf und Verkauf fallen 10 bzw. 25 Basispunkte an. Die Verzögerung von einer oder zwei Sitzungen ist in den zugrunde liegenden Modellreihen enthalten.

[Zwölfmonatsfenster](risk.csv) · [2015–2019](risk_early.csv) · [2020–November 2026](risk_late.csv). Jeden Monat nach Vorlauf startet eine neue Rechnung. Januarstarts erscheinen zusätzlich als Kalenderjahre. Die Fenster überlappen sich. Der maximale Rückgang umfasst das Anfangskapital vor Kosten. Die realisierte Volatilität misst die täglichen Änderungen vom ersten bis zum letzten Modellschluss, annualisiert mit Wurzel aus 252.

| Jüngerer Abschnitt | RE134 höherer Endwert | Median der Differenz | RE134 kleinerer Rückgang |
|---|---:|---:|---:|
| Basis, 1 Sitzung | 40/68 | +3,57 USD | 41/68 |
| Basis, 2 Sitzungen | 35/68 | +2,30 USD | 39/68 |
| Stress, 1 Sitzung | 32/68 | −0,27 USD | 37/68 |
| Stress, 2 Sitzungen | 31/68 | −1,60 USD | 27/68 |

Im ersten Fall erreichen die realisierten Volatilitäten im Median 5,23 % für RE134 und 5,33 % für RE81. Die absolute Differenz innerhalb eines Fensters beträgt im Median 0,47 Prozentpunkte. Ein gemeinsames Ziel garantiert kein gleiches Ergebnis. Die zusätzlichen Umsatzkosten betragen im Median 2,25 bzw. 1,18 USD. Bei den fünf Kalenderjahren liegt RE134 dreimal vorn, unter Stress nur einmal. Im früheren Basisfall mit einer Sitzung liegt RE134 in 38 von 45 Fenstern vorn. Eine stabile Überlegenheit ist offen.

## QT146–150 · ALGO 120

[Ausführungsprüfung und Quellen](evidence.md) · Fünf Tests zur Zeit- und Preiszuordnung mit `python -m unittest test_evidence150`, danach `python evidence150.py`.
Der Ausführungsnachweis wird separat geführt. Die Auswertung von RE134 und die gemeinsame Kelly-Rechnung verwenden keine ALGO-Modellerträge.

## QT151–155 · Gemeinsame Verlustwochen

[Ergebnisse](joint.csv) · [Basis](joint_base.csv) · [Stress](joint_stress.csv). 53 Wochen aus QT116, 40 Anlagewochen vom 02.04.2024 bis 07.01.2025. Wochenenden und Feiertage bedingen abweichende Bewertungszeitpunkte. Eine volle Vorwoche bleibt vor jeder Entscheidung unberücksichtigt. Das gemeinsame Viertel-Kelly übernimmt die ursprünglichen Gewichte für RE134 und Residual Momentum. Zum Vergleich werden beide mit n/(n+30) multipliziert. Die Zahl n der verfügbaren Wochen steigt von 12 auf 51. Der ursprüngliche QT116-Start bleibt für beide gleich. Dies ist ein Abschlag auf den Einsatz. Der höhere Kassenbestand reduziert das Risiko.

Die wöchentlichen Zielbeträge beziehen sich auf das Vermögen nach zusätzlichen Kosten. Eine Bisektion löst diese Gleichung einschließlich Positionsdrift. Schlussverkauf am Ende. Die Spalten a und b messen die Beiträge von RE134 und Residual Momentum in USD vor gemeinsamen Umschichtungskosten. both zählt Wochen mit zwei negativen Modellrenditen, auch wenn ein Gewicht null ist.

| 1 Sitzung | Endwert USD | Max. Rückgang | Netto in 10 gemeinsamen Verlustwochen |
|---|---:|---:|---:|
| Basis | 952,24 | 12,40 % | −121,16 USD |
| Basis mit Abschlag | 983,04 | 6,14 % | −61,11 USD |
| Stress | 894,67 | 13,83 % | −122,09 USD |
| Stress mit Abschlag | 950,71 | 6,82 % | −61,74 USD |

In den zehn gemeinsamen Verlustwochen des Basisfalls war das Gewicht von RE134 jeweils null. Den Verlust trugen Residual Momentum und die Gebühren. Daraus lässt sich keine Verluststreuung zwischen zwei gleichzeitig gehaltenen Positionen ableiten.

## QT156–160 · Prüfung

Im vollständigen Checkout in research/qt141-160 mit Python ab 3.11, pandas und NumPy `sh run.sh --from-clone`. Liegt die originale TS61-Datei daily.csv.gz bereits vor, genügt `sh run.sh`. Sechs Tests prüfen Historie, Kosten, Risikogrenze und Zeitversatz. Bei jedem Lauf werden 452 RE134-Fenster gegen QT121 sowie 160 ursprüngliche Kelly-Wochenwerte und ihre Gewichte gegen QT116 geprüft. Abweichende Schlüssel, fehlende Termine oder absolute Differenzen über 0,000001 stoppen die Rechnung. Das bestätigt die Reproduktion auf bekannten Daten. Eine unabhängige Vorwärtsprüfung bleibt offen.
