# TS55/56 · Statischer Abgleich RE134 und Momentum

Stand 31.12.2026. Nur vorhandene Berichte, Tabellen und eingefrorene Zusammenfassungen geprüft. Keine Marktdaten abgerufen, keine Simulation oder neuer Test ausgeführt. Die Referenzen auf offene PRs wurden auf deren jeweiligem PR-Stand gelesen; sie sind nicht Teil des lokalen `main`-Checkouts.

## RE134 gegen eine feste SPY/QQQ/GLD-Quote

Der Vergleich ist vorhanden, aber nicht als vollständig risikogleicher Test des RE134-Signals:

- Der Vorabplan [#2884](https://github.com/Achi1984/meridian/issues/2884) definiert RE134 als RE103 mit dauerhaft 25 Prozentpunkten weniger ETF-Zielquote, mindestens 25 %. Er legt RE126 und RE103 als direkte Vergleiche fest; eine isolierte Prüfung des RE134-Signals bei unveränderter Assetquote ist damit nicht definiert.
- [PR #2898](https://github.com/Achi1984/meridian/pull/2898), insbesondere `research/re131140/README.md`, `scores.csv` und `combined.csv`, enthält dennoch die feste ETF-Kontrolle `hold`. Deren Basisgewichte sind je ein Drittel SPY, QQQ und GLD; `research/re8190/README.md` beschreibt die gleichgewichtete Haltung. Sie enthält keine BTC-Reserve. RE134 führt dagegen die BTC-Trendregel weiter und ändert seine ETF-Zielquote.
- Im jüngeren Basisfall (2020–30.11.2026, erste Eröffnung, Basiskosten) weist `scores.csv` für `hold` 1.658,98 USD Netto, 15,20 % p. a. und 24,97 % Rückgang aus; RE134 weist 883,57 USD, 9,59 % p. a. und 10,02 % Rückgang aus. Netto ist der modellierte Gewinn über den jeweiligen Startbetrag von 1.000 USD.
- Der Acht-Fälle-Aggregatvergleich in `combined.csv` zeigt für `hold` minimalen Calmar 0,606, minimale Jahresrendite 11,28 %, maximalen Rückgang 25,04 % und 449,81 USD nach Abzug der fünf besten Wochen. Für RE134 sind es 0,896, 7,87 %, 10,13 % und 322,29 USD. Keines erfüllt die drei Zielkriterien in allen acht Fällen. Die niedrigere Rückgangskennzahl von RE134 geht in diesem Datensatz mit niedrigeren Erträgen einher.
- Nicht mit dieser festen ETF-Kontrolle verwechseln: `static` in `combined.csv` ist laut dem geerbten RE111–120-Verzeichnis die statische BTC-Kontrolle gegen RE85, nicht ein statisches SPY/QQQ/GLD-Portfolio.
- Das RE134-Ergebnis selbst ist konsistent mit [#2898](https://github.com/Achi1984/meridian/pull/2898): gegenüber RE126 wird in allen acht Fällen weniger Gewinn und ein niedrigerer maximaler Rückgang berichtet; beim Calmar gewinnt RE134 sieben von acht Fällen. Die Fondsquote liegt im jüngeren Zeitraum im Mittel bei 55,42 % für RE134 und 64,76 % für RE126. Der Vergleich isoliert deshalb weder nur die Regel noch gleiche Risiko- bzw. BTC-Exposition.

[PR #2934](https://github.com/Achi1984/meridian/pull/2934), `research/m20next/core56_re134.csv`, reproduziert den jüngeren 1.737-Handelstage-Kontrolllauf aus #2898; er ist keine unabhängige Datenreihe. Für 2022–2023 weist er unter doppelten Kosten 93,51 USD Netto bei 5,63 % Rückgang aus, für 2024–30.11.2026 385,68 USD bei 7,87 %. Der gemeinsame Kontovergleich mit 60/20/20 ist dort ausdrücklich gesperrt: Es fehlen synchrone USDT/USD-Kurse und RE134-Bewertungen an allen UTC-Tagesgrenzen einschließlich Wochenenden. Monatliche Zielquoten ersetzen keine Renditereihe.

[PR #2979](https://github.com/Achi1984/meridian/pull/2979), `research/m2151/README.md` und `scores.csv`, prüft RE134 erneut als Kern gegen Trend- und Risikobudget-Varianten. Das Fenster 2020–November 2026 überschneidet #2898; die frühe Periode 2016–2019 nutzt dieselbe bereits bekannte historische Entwicklung. Die dortige Gleichgewichtung umfasst BTC, GLD, QQQ und SPY, nicht nur eine feste SPY/QQQ/GLD-Quote. Die Mischung mit RE134 erfüllt die gemeinsamen Prüfkriterien in zwei von acht Fällen; das ist kein unabhängiger Nachweis für eine feste ETF-Allokation.

**Einordnung:** Ein deskriptiver Vergleich mit einer festen Drittel-Quote existiert in den vorhandenen Ergebnissen. Er beantwortet nicht, ob die RE134-Regel bei gleicher Ausgangsallokation, BTC-Reserve, Kosten- und Kontoregel einen Vorteil hat: `hold` ist ein reines ETF-Konto, während RE134 BTC und eine signalabhängige Quote enthält. Ein Vergleich, der nur die Signalregel ändert, ist in den geprüften Ergebnissen nicht ausgewiesen.

## Vergleichbare Momentum-Reihen

### TS41 und TS42–50

[TS41, PR #3260](https://github.com/Achi1984/meridian/pull/3260), und [TS42–50, PR #3271](https://github.com/Achi1984/meridian/pull/3271), vergleichen dieselben 53 Wochen aus 2024: Residual Momentum gegen Rohmomentum, zwei Long- und zwei Short-Beine, wöchentliche Auswahl und modellierte Gebühren sowie Slippage. Die PR-Berichte nennen für 1.000 USD Endwerte von 1.637,80 bzw. 1.183,31 USD, Wochenrückgänge von 47,96 % bzw. 65,64 % und eine mittlere wöchentliche Differenz von 55,74 bp. Das deskriptive 95-%-Intervall reicht von −215,35 bis +326,19 bp; beide Reihen verfehlen die Vorgabe ohne die fünf besten Wochen. TS42 weist ausdrücklich darauf hin, dass beide Ergebnisse dieselben Wochen und bereits bekannte 2024-Daten verwenden. Das ist ein interner Paarvergleich, keine unabhängige Wiederholung.

### R42

Im lokalen Hauptcheckout sind [R42-Audit](../R42-MOMENTUM-CARRY-AUDIT-2026-09-14.md) und [R42-Zusammenfassung](../momentum-snapshots/2026-09-14/walkforward-summary.json) vorhanden. Die historische MOMENTUM-WALKFORWARD-V1-Zusammenfassung verwendet 32 Tagesschlüsse, ein 30-Tage-Ranking, vier gleich große Dollar-Beine, eine Beta-Schranke von 0,10, sieben Tage Haltedauer, 30 bp Round-Trip-Kosten und tatsächliche Funding-Abrechnungen. Von 38 geplanten Umschichtungen wurden 16 am Daten-/Beta-Gate abgewiesen; 22 Körbe schlossen mit 27,3 % Gewinnquote und Profitfaktor 0,14. Ausgewiesen werden −302,60 USD Preis-PnL, +2,54 USD Funding, −132,00 USD Kosten und −432,06 USD netto.

Der Audit trennt diese historische Wiedergabe vom damaligen Paperstand: ein offener Korb, keine geschlossenen Paper-Körbe und −3,27 USD unrealisierter Wert. Das ist kein zusätzlicher geschlossener Ergebnisdatensatz. Der Bericht verlangt vor einer Auswertung mindestens zwölf unabhängige Wochenkörbe und warnt vor Parameternachwahl am selben Sample.

R42 ist nicht direkt gegen TS41/TS42 rangierbar: anderes Universum und Zeitfenster, vier tägliche Krypto-Beine statt wöchentlicher Auswahl aus 319 Kandidaten, andere Halte-/Abrechnungsregeln und explizite Funding-Komponente. Der R42-Bericht nennt für das „extended historical input“ keinen Datumsbereich. Die Zusammenfassung enthält einen Eingabe-Hash und aggregierte Kennzahlen, nicht die zugrunde liegenden Zeitreihen; der im Bericht genannte Eingabepfad `/tmp/pairs-history.json` ist kein Bestandteil dieses Checkouts. Der R42-Output bezeichnet sich zudem als Vier-Stunden-Schlusssimulation ohne Orderbuch-Replay oder Profitabilitätsanspruch.

## Grenzen des `main`-Checkouts

- Der lokale Ausgangsstand ist der `main`-Commit `ba38ef0a3379ecfd7a3eb926d76e372659645bcf`; die Arbeitskopie ist shallow. `research/re131140`, `research/m20next`, `research/m2151` und `research/ts151/ts41` bzw. `ts42` liegen nicht in diesem Tree. Die ersten drei Ergebnisse und die TS41/42-Berichte wurden daher statisch über ihre offenen PR-Referenzen geprüft und hier nicht lokal reproduziert.
- R42s Code, Tests und aggregierte Zusammenfassung sind im Checkout; sein historischer Input fehlt. Die Ausgabe allein belegt die berichteten Kennzahlen, nicht eine unabhängige Neuberechnung.
- Es gibt keine nach diesem Abgleich neu erhobene Marktbeobachtung, keinen unabhängigen Out-of-sample-Zeitraum und keinen gemeinsamen Netto-Wochen-/Tagesdatensatz, der RE134, die feste ETF-Quote, TS41/42 und R42 auf denselben Zeitraum, dieselben Kosten und dasselbe Risiko bringt.
- Die Befunde sind ein statischer Literatur-/Artefaktabgleich. Sie ändern weder die bezeichneten Studien noch eine Handelsregel, einen Bot, Paperbetrieb, Workflow oder Freigabestatus.
