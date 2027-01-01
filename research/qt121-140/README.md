# QT121–140 · Was bringt RE134 gegenüber passiven Anlagen?

[Vorabregeln #3505](https://github.com/Achi1984/meridian/issues/3505) · [Basis #3503](https://github.com/Achi1984/meridian/pull/3503). Bestehende Historien, keine Parameterwahl oder Änderung des Betriebs.

## QT121–125 · Rendite und Rückgang trennen

Im jüngeren Basisfall mit einer Sitzung Verzögerung erzielt RE134 in 10 von 68 Zwölfmonatsfenstern mehr Endvermögen als die volle passive RE81-Anlage. In allen 68 Fenstern fällt der maximale Rückgang geringer aus. Auch gegenüber der halben Anlage bleibt der typische Renditerückstand bestehen. Die geringeren Schwankungen sind teilweise bereits durch die Risikosteuerung zu erwarten. Keiner der passiven Vergleiche garantiert identisches Risiko.

| Vergleich | RE134 vorne | Median der Differenz bei 1.000 USD | Geringerer Rückgang bei RE134 |
|---|---:|---:|---:|
| RE81 voll | 10/68 | −129,70 USD | 68/68 |
| RE81 halb | 16/68 | −21,06 USD | 64/68 |
| Cash | 55/68 | +81,48 USD | 0/68 |

**2022** ist das einzige der fünf vollständig abgedeckten jüngeren Kalenderjahre, in dem RE134 gegen die volle passive Anlage gewinnt. Von jeweils 1.000 USD verbleiben 945,19 USD gegenüber 827,50 USD. Im früheren Basisfall liegt RE134 in 20 von 45 Fenstern vor der vollen Anlage und in 29 vor der halben. Die vier jüngeren Kosten- und Verzögerungsszenarien liefern jeweils 10 Siege gegen die volle Anlage. Die Zeitfenster überlappen sich und die Szenarien teilen die Marktdaten.

[Vergleiche](passive.csv) · [2015–2019](windows_early.csv) · [2020–November 2026](windows_late.csv)

QT121 prüft die TS61-Datei und Zeitachse. QT122 verwendet die bestehende RE134-Steuerung aus SA11 mit annualisiertem Volatilitätsziel 5 %, 63 historischen Tagesrenditen, monatlicher Anpassung und maximal 100 % Gewicht. QT123 übernimmt die SA61-Kontrollen. Die passive Variante kauft den RE81-Modellanteil einmal mit 1.000 bzw. 500 USD einschließlich Kaufkosten und hält verbleibendes Cash unverzinst. Die Modellreihen enthalten ihre internen Kosten. Für zusätzlichen Umsatz einschließlich Schlussverkauf fallen 10 bzw. 25 Basispunkte an. Modellkurse sind keine ausführbaren ETF-Quotes.

QT124 startet jeden Monat nach dem Vorlauf mit frischen 1.000 USD zum ersten Schlusskurs und verkauft zum letzten Schlusskurs des zwölften Monats. Die erste Zielquote war bereits am vorigen Schluss berechenbar. QT125 wertet Januarstarts zusätzlich als Kalenderjahre aus. Beim Rückgang zählt das Startkapital vor Kosten als erster Höchststand. Alle Vergleiche verwenden ungerundete Endwerte. Ein Sieg verlangt strikt höhere Werte.

## QT126–135 · ALGO 120 und MT

Der [ALGO-Prüfstand](algo140.json) zeigt neun Abschlüsse bei +68,42 USDT. Die [18 Modellseiten](legs140.csv) sind getrennt von tatsächlichen Börsenausführungen zu bewerten. Der [MT-Prüfstand](mt140.json) enthält keine vollständige Einzelabrechnung der Finanzierung. Keine Kelly-Freigabe für diese beiden Serien.

## QT136–140 · Viertel-Kelly mit Abschlag

QT136 übernimmt je Einstieg das historische Viertel-Kelly aus QT41 und prüft die Zahl n der **strikt vorher** abgeschlossenen Trades. QT137 multipliziert den Faktor ab 30 Beobachtungen mit n/(n+30). Bei 30 Beobachtungen halbiert sich der Einsatz. Dies ist ein vorab festgelegter Abschlag und kein Konfidenzintervall. QT138 vergleicht mit dem ursprünglichen Faktor und einer nachträglich berechneten Konstanten mit gleichem mittlerem Faktor. Diese Konstante ist im Voraus unbekannt.

QT139 · [Papierkonten](paper.csv). Für acht der 155 inventarisierten Konten gibt es auswertbare Folgegeschäfte. Die übrigen werden nicht mit Nullrendite angesetzt. Gegen den konstanten Vergleich liegt die dynamische Rechnung einmal vorn, fünfmal hinten und zweimal gleichauf. Ausgewiesen werden Summen linear skalierter Nettoergebnisse ohne Wiederanlage. Gleichzeitige Positionen teilen kein Modellbudget. Es handelt sich um Einzelprüfungen, die nicht zu einem Portfoliogewinn addiert werden können.

QT140 · [Momentum](weekly.csv). In den 53 Wochen aus QT100 bleibt unmittelbar vor jeder Entscheidung eine Woche ausgespart. Nach mindestens 30 verfügbaren Vorwochen bleiben 22 Wochen je Modell und Kostenfall. Anders als bei den Papierkonten wird hier wöchentlich wiederangelegt. Bei Residual Momentum im Basisfall sinkt der Rückgang mit Abschlag von 7,36 % auf 3,85 %. Das Endvermögen fällt von 1.012,60 auf 1.011,62 USD. Der konstante Vergleich kommt auf 1.008,22 USD. In den drei übrigen Fällen liegt die Konstante vorne. Ein verlässlicher Vorteil des variablen Einsatzes ist offen.

## Reproduktion

Im vollständigen Checkout in research/qt121-140 mit Python ab 3.11, pandas und NumPy `sh run.sh --from-clone`. Bei bereits vorliegender TS61-Datei genügt `sh run.sh`. Sieben Tests für windows140 prüfen Kosten, Datenabdeckung, Zeitgrenzen, Faktor und Vergleichsrechnung.

[QT126–135 und Eingabebelege](execution.md) separat mit `sh run_exec.sh` (fünf Tests) prüfen. Optionale Gegenrechnung mit check_refs.py und den Modulen aus [Copilot #3508](https://github.com/Achi1984/meridian/pull/3508) bei 7e01d5e7a19e4df06f535fc8f8b803d6dfa4f8cc sowie [Claude #3507](https://github.com/Achi1984/meridian/actions/runs/53144863970) im PYTHONPATH zusätzlich zu den Modulpfaden aus run.sh. Alle 1.356 passiven Vermögensverläufe und vier Finanzierungsszenarien stimmen überein. Das prüft die Rechnung, fehlende Ausführungen und Finanzierungsdaten bleiben offen.
