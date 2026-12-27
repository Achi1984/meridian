# M21.151–200 · Konzentration von Kern und Satellit

**Die Monatsregel verkürzt die Phasen hoher Konzentration. Sie garantiert keine Obergrenze.** Nur in vier von 16 Vergleichen wächst das Endkapital gegenüber dem Original. Wir behalten das Original als Vergleich und aktivieren keine Variante.

[Vorabplan #2985](https://github.com/Achi1984/meridian/issues/2985) · [Vorgänger](../m21101/README.md) · [Alle Fälle](scores.csv) · [Überschreitungen](breaches.csv) · [Krisen](crises.csv) · [Gesamtvergleich](summary.csv)

## 151–160 · Gemeinsames Monatsziel

600 USD im unveränderten RE134-Kern und 400 USD im Trend-Satelliten, keine Überträge. Der Satellit kauft am ersten gemeinsamen Handelstag. Er wählt die höchste positive Trendeffizienz über 20 Intervalle und gewichtet bis maximal 100 % seines Kapitals bei 10 % Zielvolatilität. Details und Gebühren wie in [M21.51–100](../m2151/README.md).

Das Limit reduziert das Zielgewicht auf den verfügbaren Platz im Zielmarkt. Vom Gesamtwert des Vortags nehmen wir 40 %, ziehen die Kernposition im selben Instrument ab und teilen den positiven Rest durch das Satellitenkapital. QQQ und SPY zählen separat, auch wenn sie dieselben Aktien halten.

Basisfall Januar 2020 bis November 2026 mit einfachen Kosten, zwei Tagen Signalabstand und erster Kerneröffnung. Die Tageszahlen beziehen sich auf 1.736 gemeinsame Bewertungen.

| Regel | Rendite p.a. | Max. Rückgang | Tage über 40 % | Längste Folge | Varianzanteil Satellit |
|---|---:|---:|---:|---:|---:|
| Original | 10,35 % | 12,27 % | 586 | 106 | 51,67 % |
| Limit | 10,58 % | 11,65 % | 362 | 64 | 48,32 % |
| Beitrag | 9,71 % | 11,56 % | 288 | 43 | 43,41 % |
| Beide | 9,50 % | 11,03 % | 184 | 22 | 40,96 % |
| Korrelation mit Limit | 7,72 % | 8,47 % | 28 | 21 | 23,91 % |

Am 2. Januar 2020 startet der Kern ohne Bestand. Beide Teile kaufen GLD. Am Tagesende entfallen 142,29 USD im Kern und 399,53 USD im Satelliten auf Gold, zusammen 54,17 % des Depotwerts. Am 31. Januar sind es 55,04 %. Nach Januar erreicht QQQ mit Limit noch 45,67 %. Von 33 Phasen über 40 % beginnen elf am monatlichen Umschichtungstag und 22 dazwischen. Die Zahl der Phasen steigt gegenüber 20 im Original, ihre Gesamtdauer sinkt. Die Messung erfasst weder Intraday-Spitzen noch eine eindeutige Ursache jeder Überschreitung.

## 161–170 · Beitrag zum Risiko

Wir teilen die täglichen Wertänderungen beider Teile durch den gestrigen Gesamtwert. Der Beitrag ist die Kovarianz der Satellitenrendite mit der Gesamtrendite geteilt durch deren Varianz. Bei mehr als 40 % über die letzten 20 abgeschlossenen Intervalle halbieren wir das ursprüngliche Ziel vor Anwendung des Limits. Bei fehlender Historie oder Nullvarianz entfällt die Halbierung. Der in der Tabelle ausgewiesene Anteil über das Gesamtfenster kann vom Auslöser abweichen.

Im Basisfall kürzt die Kombination 30 Monatsziele wegen des Beitrags und 15 wegen des Limits. Beide Eingriffe können zusammenfallen. Der Satellit trägt zum jeweils größten Depotrückgang 5,62 statt 9,16 Prozentpunkte bei. Der Endwert sinkt um 102,87 USD gegenüber dem Original.

## 171–190 · Korrelation und Reserve

Bei gleichem Kernbestand reduzieren wir alternativ das Ziel um den positiven Anteil der Korrelation zwischen Kern und Zielmarkt über die letzten 20 abgeschlossenen Renditen. Anschließend gilt das Limit. Ohne Messwert entfällt der Korrelationsabzug. Durchschnittlich bleiben im Basisfall 80,90 % des Satelliten in bar. Der geringere Rückgang geht mit deutlich weniger Marktbeteiligung einher.

Freies Satellitenkapital bleibt bis zum nächsten Monatstermin verfügbar. Nur die beiden Zinsvarianten rechnen mit DGS3MO, zwei Beobachtungen verzögert, abzüglich 0,5 Prozentpunkten, mindestens null, nach Kalendertagen auf 365-Tage-Basis. Die modellierten Zinsen von 45,33 USD im Original und 59,15 USD bei der Kombination sind keine zugesagten Erträge. Vergleiche erfolgen bei gleicher Zinsannahme.

## 191–200 · Entscheidung

Zwei Fenster von 2016 bis 2019 und 2020 bis 30. November 2026, einfache und doppelte Kosten, Signal zwei oder drei gemeinsame Tage zurück, Kern an erster oder zweiter Eröffnung. Unterschiedliche Schlusszeiten von BTC und US-ETFs begrenzen die Aussagekraft. Der 4. September 2020 fehlt im gemeinsamen Kalender. 2027 ist gesperrt. Keine Parametersuche.

| Regel | Minimum p.a. | Größter Rückgang | Alle Kriterien |
|---|---:|---:|---:|
| Original | 9,19 % | 13,91 % | 4/16 |
| Limit | 9,48 % | 12,60 % | 4/16 |
| Beitrag | 8,47 % | 12,83 % | 0/16 |
| Beide | 8,40 % | 12,15 % | 0/16 |
| Korrelation mit Limit | 6,69 % | 8,62 % | 0/16 |
| Original mit Zins | 9,72 % | 13,71 % | 4/16 |
| Beide mit Zins | 9,06 % | 11,88 % | 0/16 |

Extremwerte können aus verschiedenen Fällen stammen. Alle Fälle bleiben unter 15 % Rückgang und nach Abzug der fünf besten positiven Monatsgewinne in USD im Plus, ohne Neuberechnung der Positionsgrößen. Für die Freigabe müssen außerdem in jedem Fall 12 % annualisierte Nettorendite erreicht werden und die untere 95-%-Intervallgrenze des mittleren monatlichen Nettovorteils gegenüber RE134 positiv sein. Gepaarter Bootstrap mit 10.000 Ziehungen, Startwert 2151. Die ergänzende Prüfung mit zyklischen Dreimonatsblöcken ergibt beim Limit nur zwei positive Untergrenzen gegen RE134. Die Fälle sind abhängig.

Im ersten Quartal 2020 verliert die Kombination im Basisfall 1,49 % gegenüber 1,70 % im Original. 2022 sind es 7,26 % gegenüber 7,74 %. Das Limit allein bringt 2022 praktisch keine Verbesserung. Für einen verbindlichen Höchstanteil müssten vor dem Kauf auch geplante Kernorders berücksichtigt und die Gewichte danach laufend kontrolliert werden.

## Reproduktion

Python 3.11 mit NumPy, pandas und PyArrow. DATA als absoluten Pfad zum archivierten Ordner research/re131140 aus #2898 exportieren. Im Modulordner ausführen.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```

[Claude #2986](https://github.com/Achi1984/meridian/actions/runs/52113729176) liefert die unabhängige Limitformel für 4.192 Entscheidungen. [Copilot #2988](https://github.com/Achi1984/meridian/pull/2988) prüft 3.144 Beitragsentscheidungen mit exakter Bruchrechnung. Ein getrennter Test rechnet die Kennzahlen aus den 112 täglichen Depotverläufen nach und vergleicht alle 16 Originalfälle mit dem Vorgänger. Temporäre Bestands- und Entscheidungsdateien bleiben außerhalb des Repositories.
