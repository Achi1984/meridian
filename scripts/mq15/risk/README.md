# MQ14 · Wie stark konzentrieren vier Laufzeiten dasselbe Risiko?

**Die Obergrenze von 500 USDT je Coin senkte den maximalen Rückgang in beiden kurzen Fünf-Coin-Fenstern.** Sie reduzierte allerdings auch die Gewinne. Gegenüber pauschal halbierten Positionen erzielte sie in beiden Fenstern mehr Gewinn, im ersten Fenster bei etwas höherem Rückgang. Für ALGO allein wirkte die Grenze annähernd wie eine Halbierung. Keine Freigabe und keine Änderung bestehender Konten.

## Gemeinsames Konto mit ALGO, ENA, ETC, ICP und LTC

Ergebnisse in USDT bei 1.000 USDT Startkapital. A umfasst den 23.10.2026 ab 01:00 UTC bis 02.12.2026, B den 03.12. bis 20.12.2026. Getrennte Kontostarts. Die letzten beiden Spalten stammen aus der Simulation mit doppelten Handelskosten.

| Fenster | Zuteilung | Netto | Max. Rückgang | Netto 2× | 2× ohne beste Episode |
|---|---|---:|---:|---:|---:|
| A | ungekürzt | 165,06 | 12,97 % | 85,29 | 24,93 |
| A | Grenze je Coin | 127,97 | 7,48 % | 75,39 | 42,48 |
| A | pauschal halbiert | 83,58 | 6,91 % | 43,87 | 12,32 |
| B | ungekürzt | 402,10 | 9,12 % | 325,77 | 88,58 |
| B | Grenze je Coin | 250,72 | 4,93 % | 205,71 | 72,70 |
| B | pauschal halbiert | 201,13 | 5,33 % | 162,96 | 44,29 |

In A kürzte die Grenze 159 von 320 Teilpositionen, in B kürzte sie 179 und blockierte zwei vollständig. Die Teilpositionen überlappen sich und sind keine unabhängigen Beobachtungen. Die Doppelbelastung aus Kosten und Gewinnentfernung verändert die Reihenfolge der Varianten zwischen den Fenstern. Die Auswahl der fünf Märkte und der Zeiträume beruht auf bekannten Daten. Der Mehrwert einer Obergrenze über eine reine Größenreduktion hinaus ist damit nicht gesichert.

## Berechnung und Grenzen

Die [Vorabregeln](PLAN.md) legen das Experiment fest. Vier Teilbudgets von je 250 USDT handeln 60, 120, 240 und 480 Minuten. Der gemeinsame Topf wird bei gleichzeitigen Signalen innerhalb jeder freien Laufzeit gleichmäßig auf die signalgebenden Coins verteilt. Der Einstieg folgt der festen Long-Regel V12.67 aus MQ09. In der vorigen abgeschlossenen 15-Minuten-Kerze liegt das Hoch mindestens 2 % über der Eröffnung vier Kerzen vor dem Einstieg. Der Schluss liegt unter der eigenen Eröffnung und mindestens 0,5 % unter dem Hoch. Das Volumen erreicht mindestens das 1,5-Fache des Medians der 96 vorherigen Kerzen.

Die Grenze gilt für das Einstiegsnominal bei Aufnahme einer neuen Position. Kursbewegungen können den Marktwert darüber heben. Sie beschränkt weder den Verlust noch die Abhängigkeit zwischen unterschiedlichen Coins. Halbierung nutzt die Hälfte des sonst verfügbaren Einzelbudgets. Keine Umschichtung zwischen Teilbudgets.

Das Modell nutzt die jeweilige Eröffnung als Preis, 7 oder 14 Basispunkte je Seite inklusive angenommener Slippage und archiviertes Funding mit Eröffnung als Referenz. Eine tatsächliche Ausführung ist nicht belegt. Zwischen den Viertelstunden auftretende Verluste fehlen im Drawdown. Am Ende von B wurde je Simulation eine noch offene Position zum letzten Eröffnungskurs einschließlich Ausstiegskosten bewertet und geschlossen. Deshalb und wegen der gemeinsamen Zuteilung ist die Rechnung nicht mit den Einzelkonten von MQ09 identisch.

[Alle 24 Kombinationen](results.csv) mit dem Kontrollfall ALGO, den Kosten und dem Abzug der besten positiven Episode je Kontopfad. Die Episoden gruppieren Rohsignale je Coin mit weniger als 24 Stunden Abstand zum letzten Signal. Entfernt wird jeweils nur die gewinnstärkste einzelne Coin-Episode über alle Laufzeiten. Marktweite Wellen können über andere Coins weiter enthalten sein. Der Abzug erfolgt ohne Wiederanlage und ohne Neuberechnung der späteren Größen.

## Reproduktion

OKX-Archiv aus GitHub-Actions-Artefakt 17409008188 im Meridian-Repository. Prüfsumme in cap.py. Je Coin 5.760 Viertelstundenkerzen und 180 Funding-Zeitpunkte. Aus diesem Verzeichnis vor dem Wiener Stichtag mit Python 3.12 ausführen.

    python cap.py /pfad/zum/archiv.zip
    python -m unittest -q
