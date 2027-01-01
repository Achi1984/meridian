# QT101–120 · Wie viel trägt die zweite Strategie bei?

[Vorabregeln #3498](https://github.com/Achi1984/meridian/issues/3498) auf [QT81–100 #3497](https://github.com/Achi1984/meridian/pull/3497). Offline-Diagnose auf bereits ausgewerteten Modellreihen. Keine Aktivierung oder Anpassung bestehender Konten.

**Entscheidung** · RE134 einzeln als Kontrollanlage behalten. Die inverse Volatilitätsgewichtung erzielt gegenüber der hälftigen Aufteilung deutlich geringere Rückgänge. Sie hält im Basisfall im Mittel 93,20 % in RE134. Eine nachträglich ergänzte Kontrolle mit RE134 allein erzielt in allen vier Fällen höhere Endwerte. Ein zusätzlicher Renditevorteil der Beimischung ist damit offen.

## QT101–105 · Aufteilung nach ETF-Ziel und Kalenderjahr

[strata.csv](strata.csv) gliedert die 532 Monatsintervalle aus QT81 nach Zeitraum, Modellkosten, Verzögerung, ETF-Ziel und Startjahr. Jeweils getrennt stehen die monatlichen Renditedifferenzen RE134 minus RE81 in Basispunkten bei einem BTC-Ziel von 0 USD und 50 USD. contrast_bp ist der zweite Mittelwert abzüglich des ersten. Fehlende Gruppen erzeugen keinen Kontrast. Die Zeilen mit year=all umfassen dieselben Monate wie die Jahreszeilen.

| Jüngerer Basisfall, eine Sitzung Verzögerung | Monate ohne / mit BTC-Ziel | Differenz ohne Ziel | Differenz mit Ziel | Kontrast |
|---|---:|---:|---:|---:|
| 25 % ETF | 16 / 7 | −13,37 | −25,93 | −12,56 |
| 50 % ETF | 3 / 10 | −17,79 | +28,87 | +46,66 |
| 75 % ETF | 12 / 30 | −5,44 | +19,94 | +25,37 |

In nur 56 von 132 besetzten Jahresgruppen kommen beide BTC-Zustände vor. Die Fälle teilen dieselben historischen Monate. Der positive Gesamtkontrast aus QT81 gilt nicht durchgehend innerhalb vergleichbarer ETF-Ziele. Weitere Marktbedingungen bleiben unkontrolliert. Kein isolierter BTC-Beitrag und kein Anlass für einen neuen Filter.

## QT106–110 · Verlustbeiträge von Residual Momentum

[downside.csv](downside.csv) skaliert 53 Nettowochen linear mit 1 bzw. 0,25. Die restliche Liquidität bleibt unverzinst. Bei 1.000 USD Anfangskapital sank der maximale Rückgang im Basisfall von 47,96 % auf 13,80 %, der Endwert von 1.637,80 auf 1.179,10 USD. Ab dem 27.08.2024 lag die schwächste Woche bei −21,83 % bzw. −5,46 %. Die fünf größten Verlustbeträge in USD, jeweils bezogen auf das Vermögen zu Wochenbeginn, verursachten 48,21 % bzw. 47,18 % der Summe aller negativen Beiträge. Diese Summe kann das Startkapital übersteigen. Sie ist kein maximaler Rückgang.

## QT111–115 · 40 gemeinsame Auswertungswochen

[portfolio.csv](portfolio.csv) und [log.csv](log.csv) nutzen 53 TS41-Wochen sowie jeweils den vorherigen RE134-Schluss aus QT91. Die Tage der Marktbewertung weichen durch Wochenenden und Feiertage ab. Modellanteile sind keine ausführbaren Einzelorders. Für Woche i ab Index 13 gehen nur die Renditen vor Index i−1 in die wachsende Stichprobe ein. Der unmittelbar vorherige Abschluss bleibt draußen. Erster Einsatz 02.04.2024, Ende 07.01.2025. Ohne Hebel und Shorts auf Ebene der Modellgewichte. Residual Momentum selbst enthält Long- und Short-Positionen.

Inverse Volatilität gewichtet beide Komponenten proportional zum Kehrwert ihrer bisherigen wöchentlichen Stichprobenstandardabweichung. Das Referenzkonto hält jeweils 50 %. Jeder Vergleich beginnt separat mit 1.000 USD. Umschichtungskosten von 10 oder 25 Basispunkten fallen auf tatsächlich im Modell verschobene Beträge an. Die Rechnung löst die Zielbeträge nach Kosten und verkauft zum Schluss. Die eingebetteten Kosten der Ausgangsreihen bleiben enthalten.

| Modell, eine Sitzung Verzögerung | Endwert USD | Max. Wochenrückgang | Stress-Endwert USD |
|---|---:|---:|---:|
| Hälftig | 945,54 | 22,66 % | 872,72 |
| Inverse Volatilität | 1.043,37 | 3,65 % | 1.025,95 |
| Je 12,5 % | 990,57 | 6,03 % | 970,91 |
| Gemeinsames Viertel-Kelly | 952,24 | 12,40 % | 894,67 |

Ergänzende Kontrolle nach dem ersten Lauf, ausdrücklich außerhalb der Vorabvergleiche · 100 % RE134 im gleichen Zeitfenster mit Kauf und Schlussverkauf kostenbereinigt 1.055,47 USD im Basisfall bzw. 1.049,54 USD unter Stress. Die vier Szenarien sind keine unabhängigen Wiederholungen.

## QT116–120 · Kelly, Abdeckung und Reproduktion

Die QT80-Funktion maximiert die historische Summe der logarithmischen Vermögensänderungen mit nichtnegativen Modellgewichten und Gesamtsumme bis eins. Beide Gewichte werden geviertelt, der Rest bleibt in Cash. Die 25 % gelten als Obergrenze am Anpassungstermin. Die Gebühren des zusätzlichen Portfolios werden im Ergebnis berücksichtigt. Im Vergleich zu je 12,5 % ergibt gemeinsames Viertel-Kelly in allen vier Fällen weniger Endvermögen und tiefere Rückgänge.

[availability.json](availability.json) übernimmt den eingefrorenen QT100-Prüfstand mit neun ALGO-120-Abschlüssen und ungeklärter MT-Finanzierung. Keine gemeinsame Wertreihe dieser Konten mit RE134. Die erste neue TS48-Woche schließt am 12.01.2027 um 00:00 UTC. Der unabhängige [Import](../qt81-100/forward100.py) bleibt getrennt. Testdaten prüfen Frist, geänderte Vergangenheit und fehlende Kelly-Historie. Es gibt keinen neuen Vorwärtsgewinn.

Im vollständigen Checkout in research/qt101-120 mit Python ab 3.11, pandas und NumPy genügt `sh run.sh`. Sieben Tests kontrollieren Abdeckung, Kosten, Informationsstand, Gewichte, Verluste und Vorwärtsdaten. Die optionale Gegenrechnung benötigt fees_ref.py auf PYTHONPATH. Sie prüft 640 Zielabrechnungen und 16 Schlussverkäufe mit `python check_refs.py` bei denselben Modulpfaden wie in run.sh.

Claude hat in [Lauf 53136018977](https://github.com/Achi1984/meridian/actions/runs/53136018977) die separate Referenz für #3501 geliefert. Archiv-SHA256 `8091450d3838c6e7fc3c22db6aef154966b8dc11f94076b865f567bc29a6abee`. Zehn Referenztests und der lokale Abgleich aller 656 Abrechnungen bestanden.
