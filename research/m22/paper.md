# M22.21–30 · Abgleich der Paper-Ausführungen

**ALGO 240 ist für die Abrechnung prüfbar. Die tatsächliche Ausführbarkeit am Markt bleibt offen.** Für das monatliche 60/40-Portfolio, die Reservierungsregel und RE134 lag kein passendes Paper-Journal mit demselben Instrument, Signal, Handelsplatz und Modell vor. Die folgenden Resultate zählen daher nicht als Validierung dieser Kandidaten.

## 21–25 · Nachrechnung

Die private Auswertung verwendet V12.67 auf ALGO-USDT-SWAP, vier Stunden Haltedauer. Sie verknüpft jeden Einstieg eindeutig mit einem Ausstieg, prüft den 15-Minuten-Takt, das Startbudget von 1.000 USDT, die Stückzahl, Gebühren, Funding mit Vorzeichen und den Kontostand. Die feste Schattenrechnung muss mit der protokollierten Abrechnung einschließlich doppelter Kosten übereinstimmen. Fehlende, doppelte, überlappende oder offene Fälle führen zum Abbruch. Alle vier abgeschlossenen Paare stimmen überein.

Die Vergleichsrechnung nutzt das OKX-Archiv aus #2195 wie MQ09. Sie beginnt nach 100 Vorlaufkerzen am 23.10.2026 um 01:00 UTC und endet am 30.11.2026. Auf eine rote Viertelstundenkerze mit Hoch mindestens 2 % über der Eröffnung vier Kerzen vor dem Einstieg, Schluss mindestens 0,5 % unter dem Hoch und Volumen mindestens 1,5-mal dem Median der 96 vorherigen Kerzen folgt der modellierte Kauf zum nächsten Eröffnungskurs. Eine Position, höchstens 1.000 USDT und höchstens Kontowert. Funding nach Einstieg bis einschließlich Ausstieg. Keine nachträgliche Auswahl einer anderen Haltedauer.

## 26–30 · Vergleich und Grenzen

Historisch ergeben sich 13 abgeschlossene Positionen, keine offene Position und +155,02 USDT nach sieben Basispunkten je Seite. Bei 14 Basispunkten und jeweils neu berechneter Stückzahl verbleiben +136,67 USDT. Nach zusätzlichem Abzug der drei größten Gewinne ohne Neubelegung bleiben +22,89 USDT. Im getrennten Dezember-Paperfenster kippt das Vorzeichen beim Entfernen der drei besten Abschlüsse. Bei vier Fällen bleibt dabei genau ein Abschluss. Daraus lässt sich keine stabile Rendite ableiten.

Die Paperpreise stammen aus Kerzen, Funding aus dem Journal. Die Schattenrechnung verwendet dieselben Eingangsdaten. Die Zeitfenster überlappen sich nicht. Für keinen der vier Abschlüsse liegen unabhängige zeitgleiche ausführbare Kurse und Empfangszeiten vor. Es gibt daher keinen gemessenen Slippage- oder Latenzwert. Der Dezember dient ausschließlich der Betriebsdiagnose. Daten ab 2027 Wiener Zeit sind gesperrt.

## Lokal nachrechnen

SNAPSHOT bezeichnet den bereits exportierten privaten Stand des Zweigs v12-algo-240 bei b8a35f0a9ea77dcc501e59f456408d89a729bd50 vom 27.12.2026, 13:30 UTC, mit state.json und dem Ordner events. ARCHIVE ist die unveränderte ZIP aus #2195 mit alt-results/ALGO.json. Das Skript prüft den Archivhash und gibt nur Summen aus. Keine Kontodateien oder privaten Exporte einchecken. Python 3.11 im Modulverzeichnis.

```sh
python -m unittest test_paper22
python paper22.py "$SNAPSHOT" "$ARCHIVE"
```
