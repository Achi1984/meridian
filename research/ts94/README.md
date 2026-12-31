# TS94–96 · Wie viel Verlust deckt das gemeinsame Budget?

[Vorabregeln #3339](https://github.com/Achi1984/meridian/issues/3339) · 31.12.2026 · Historische Nominalsimulation

**Bei der angenommenen Gegenbewegung von 5 % plus 0,5 % Schließungskosten reicht die gemeinsame Grenze von 10 USDT. Bei 10 % plus Kosten steigt der modellierte Verlust auf bis zu 19,09 USDT.** Ein Marktpreiswechsel, eine Lücke, eine Liquidation oder höhere Kosten können die Annahmen verletzen. Diese Zahlen sind keine realisierten Verluste oder garantierten Obergrenzen.

## Drei abgeschlossene Momentum-Wochen

Gemeinsamer Ausschnitt 12.12.2026 19 Uhr bis 29.12.2026 00 Uhr UTC, insgesamt 389 Stunden. Die Wochen beginnen am 8., 15. und 22. Dezember. Die erste ist erst ab dem Beginn der Paperdaten sichtbar. Für Residual- und Rohmomentum ergeben sich dieselben Summen, da beide Körbe dieselben absoluten Zielgewichte verwenden. Die Auswahl der einzelnen Instrumente unterscheidet sich.

| Ansatz | Nominalspitze in USDT | Verlust bei 5 % plus Kosten | Verlust bei 10 % plus Kosten | Stunden über 10 USDT bei 5 % / 10 % |
|---|---:|---:|---:|---:|
| QF51 plus voller Momentum-Korb | 1.181,82 | 65,00 | 124,09 | 389 / 389 |
| Gemeinsame Grenze, hälftig geteilt | 181,82 | 10,00 | 19,09 | 0 / 140 |

Die offene Woche ab 29.12. bis zum letzten erfassten Abschluss am 30.12. um 18 Uhr UTC umfasst separat 42 Stunden. Die Spitzen bleiben gleich. Die unkoordinierte Variante überschreitet in beiden Szenarien 42 Stunden die 10 USDT, die begrenzte Variante 0 bzw. 14 Stunden.

## TS94 · Budget

- [QF51 #3330](https://github.com/Achi1984/meridian/tree/565dbbeab422113d575daf38ca2db2eb6a52223c/research/qf51) liefert die unveränderte lots.csv aus 39 abgeschlossenen Modellanfragen. Das Intervall einer Position beginnt einschließlich und endet ausschließlich. Die offene WLD-Position ist außerhalb der Auswertung. Das gemeinsame ALGO-Los besteht aus seinen zugeteilten Ausstiegsteilen. Jeder Teil wird einmal bewertet und endet zum eigenen Modellzeitpunkt. Der zusätzliche ALGO-Einstieg am 22.12. um 23:30 UTC entfällt nach QF51. Gegenüber QF31 sinkt die Überschneidung dadurch von 140 Stunden und 45 Minuten auf 140 Stunden.
- [TS87 #3329](https://github.com/Achi1984/meridian/tree/1060f29e55a0572973555953e1eb60bde8b120ab/research/ts87) liefert die alternativen Momentum-Körbe aus je vier gleich großen Positionen. Der Vergleich addiert jeweils einen Korb von 1.000 USDT zur bestehenden QF51-Belegung. Keine Aufrechnung von Long und Short.
- Feste gemeinsame Grenze von 10 / 0,055 USDT brutto. Momentum erhält die Hälfte, rund 90,91 USDT, aufgeteilt auf vier Beine. QF51 erhält die andere Hälfte durch Halbierung jeder vorhandenen Teilzuteilung. Freie Beträge werden nie nachverteilt. Alle Beträge werden erst für die Ausgabe gerundet. Eine Toleranz von 0,0000000001 USDT berücksichtigt die gelieferten Fließkommazahlen.

## TS95 · Konzentration und Abdeckung

Die höchste ALGO-Belegung im gemeinsamen Modell beträgt 90,91 USDT und erreicht 50 % des gleichzeitig belegten Nominals. WLD erreicht 50 USDT. Es gab in den ausgewerteten Zeitabschnitten keine gleichzeitige Belegung desselben Basiswerts durch Momentum und die Papergruppe. Die Anteile in assets.csv sind einzelne Höchstwerte zu möglicherweise verschiedenen Zeitpunkten.

combine verlangt für alle angeforderten Strategien zeitgleiche, vollständige Bestände mit eindeutigen Teilpositions-IDs und Bruttonominalen in USDT. Ein ausdrücklich leerer Bestand gilt als beobachtet. Fehlt ein Arm oder weichen die Zeitpunkte ab, bricht die Rechnung ab. Für RE134 endet die letzte verfügbare Modellreihe bereits am 30.11.2026. Für weitere Konten fehlen synchrone Positionen. Die Gesamtbelegung sämtlicher Meridian-Konten bleibt unbekannt.

## TS96 · Stresstest und Wiederholung

Die Rechnung multipliziert das belegte Einstiegsnominal mit 0,055 bzw. 0,105. Sie misst den Gegenbewegungsstress unter konstanten Nominalen, ohne Kursdrift, Margin, Funding oder Handelsgewinn. Ein kleineres Nominal kann auch den Ertrag verringern. Die Zeitanteile beschreiben die Dauer einer hypothetischen Überschreitung im Szenario. Es wurden keine tatsächlich beobachteten Verluststunden ermittelt.

Im Verzeichnis research/ts94 mit Python 3.12 ausführen. Keine externen Pakete oder Netzwerkzugriffe.

    python -m unittest
    python budget.py

Die Eingaben werden per SHA-256 geprüft. results.csv trennt abgeschlossene und offene Wochen nach Modell und Budgetvariante. Keine automatische Anwendung auf Paperbots oder M19.183.

## TS96 · Unabhängige Rechnung

Claude (#3340, Lauf 52944536728) rechnet ab 08.12. mit einem durchgängigen Momentum-Korb. Diese Rechnung umfasst vor dem 29.12. insgesamt 504 Stunden. Die erste belegte Paperposition beginnt erst 115 Stunden später. Daher werden hier nur die gemeinsamen 389 Stunden gewertet. Der ergänzte Test CommonWindow schneidet die unabhängige Rechnung auf denselben Zeitraum zu und prüft beide Szenarien und beide Momentum-Arme. Beide Rechnungen ergeben 140 Stunden über dem Budget beim größeren Schock mit hälftiger Aufteilung. Im Verzeichnis ../ts94-claude mit python -m unittest und python nominalpruefung.py --file ../ts94/lots.csv prüfbar.
