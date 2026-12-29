# Achi 3111 · Gemeinsame BTC/ETH-Risiken

Nur synthetischer Rechentest zu #3111. Keine realen Kurse, Orders, Konten oder Holdout-Daten. Keine Registrierung oder Freigabe. Lokal im Ordner mit Python 3.10+ ausführen.

```sh
python3 -B -m unittest -v
python3 -B paired.py
```

Die frei erfundene Folge enthält Aufschwung, Gegenlauf, Schwankung und Einbruch. 48 Balken dienen der Kalibrierung, 72 der mechanischen Prüfung. Beide Reihen bilden dieselben Marktzeiten ab. 47 gemeinsame Long-Signale sind belegte Zeitpunkte im Beispiel, keine unabhängigen Trades. Für Balken t stehen acht Renditen bis einschließlich t−2 zur Verfügung. Ein Balken Verzögerung simuliert den Zeitversatz. Bei positivem kumuliertem Ertrag wird die betreffende Seite gehalten.

| Variante | Zu Beginn jedes Balkens |
|---|---|
| trend | 49 % pro aktivem Instrument, Rest Barreserve |
| cap | Bei zwei aktiven Instrumenten jeweils 30 %, sonst unverändert |
| matched | Gleicher konstanter Kürzungsfaktor für alle trend-Gewichte, im Kalibrierabschnitt so bestimmt, dass der quadratische Mittelwert des Verlusts bei einem gemeinsamen 5-%-Schock dem von cap entspricht |
| defensive | Wie cap, danach bei mehr als 2,5 % Standardabweichung je Balken das betroffene Gewicht halbieren |
| hold | Einmalig 50/50 kaufen nach Abzug der Einstiegskosten und halten |

Jeder Vergleich startet mit 1.000 Recheneinheiten. Nur Spot, Barreserve unverzinst, kein Hebel, kein Funding. Pro gehandelter Seite 10 Basispunkte Gebühr, 5 halber Spread und 10 Slippage als fiktive Annahmen. Im Stress alle drei verdoppeln. Umschichtung nach gedrifteten Beträgen, Erwerb und abschließender Verkauf kostenpflichtig. Drawdown von der bisherigen Spitze einschließlich Startkapital an Balkenschlüssen. Schockmaß in Prozent des Kapitals vor dem jeweiligen Handel. Die Kalibrierung gleicht weder realisierte Volatilität noch künftige Risiken an.

**Kontrollbefund des Beispiels.** Bei doppelten Kosten sinkt der maximale Rückgang von 8,48 % (matched) auf 8,25 % (cap), zugleich sinkt das Netto von +39,05 auf +35,24. Damit scheitert im Beispiel das Doppelziel aus geringerem Rückgang und mindestens gleichem Netto. Defensive Halbierung fällt auf −13,93. Die synthetische Folge prüft diese Mechanik, sie lässt keine Schlussfolgerung zur Marktprofitabilität zu.

Vor jeder echten Untersuchung gelten der rollierende Vertrag und die unabhängige Scope-Prüfung. Keine Übernahme dieser Demonstrationsparameter als optimierte Strategie.

## Grenzen des Vergleichs nach Gegenprüfung (#3119)

Es gilt ausschließlich ein voller Balken Verzögerung. Die erste positive Beobachtung im letzten Kalibrierbalken kann erst am zweiten Auswertungsbalken zu einer Position führen. Der Test prüft dafür Netto und Kosten des gesamten Laufs. Über andere Verzögerungen lässt sich daraus keine Aussage ableiten.

Bei zwei aktiven Instrumenten ist der modellierte Verlust unter einem gemeinsamen 5-%-Schock für `matched` mit 3,0874 % des Kapitals relativ rund 2,9 % höher als für `cap` mit 3,0000 %. Bei nur einem aktiven Instrument beträgt er 1,5437 % gegenüber 2,4500 %. Gleicher quadratischer Mittelwert im Kalibrierfenster bedeutet daher kein gleiches Spitzenrisiko. Die zusätzliche Halbierung in `defensive` senkt in diesem Beispiel den maximalen Rückgang gegenüber `cap` bei keiner Kostenstufe und vermindert das Netto.
