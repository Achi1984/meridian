# M21.01–50 · Ranglisten, Marktvergleich und Kapitalverteilung

**Keine Aktivierung.** Der Scanner wählte im Basisfall in 130 von 131 Monaten BTC. Im jüngeren Fenster erzielte er genau das Ergebnis einer konstanten Zielquote von 40 % BTC. Der maximale Rückgang lag mit 48,92 % weit über der vorab festgelegten Grenze von 15 %. Die Marktbewegung im Verhältnis zu Kosten liefert hier kaum Abwechslung zwischen den Märkten.

[Prüfplan #2970](https://github.com/Achi1984/meridian/issues/2970). Ausschließlich Entwicklungsdaten bis einschließlich 30.11.2026 UTC. 2027 ist gesperrt. Keine Order, kein Eingriff in Konten, Zeitpläne oder Workflows.

## 01–10 · Vergleichbarkeit

[Historische Ranglisten](rank.md) enthalten 51 RE-Modelle und 24 M20-Varianten. RE134 bleibt die Vergleichsgröße, weil die volle Verzinsung von RE141 nicht belegt ist. Bei M20 verliert selbst das nach dem niedrigsten Netto führende Modell nach Abzug der fünf besten Wochen im frühen Fenster Geld.

paper.py erzeugt separat eine private Offline-Ansicht. Sie ordnet die aktuellen Sammeldaten nach Quellgruppe, Einheit und gemeldeter Nettorendite. Einträge ohne Prozentwert oder älter als 24 Stunden bleiben ohne Rang. Diese Altersgrenze bewertet keine individuelle Sollfrequenz. Unvollständige Angaben zu Kosten, Funding und offenen Positionen erlauben keine direkte Hochrechnung. Cubrik-Laufmeldungen sind separat ausgewiesen. Rohdaten, Kontowerte und gerenderte Seite bleiben außerhalb des Repositories.

## 11–20 · Scanner

USD-Reihen aus dem RE-Archiv. Dividendenbereinigte Tageswerte von QQQ für Nasdaq 100, SPY für S&P 500 und GLD für Gold sowie Coinbase BTC in USD. Es gelten gemeinsame US-Handelstage. Wochenendbewegungen von BTC sind im nächsten gemeinsamen Intervall enthalten. Am 04.09.2020 fehlt der BTC-Wert. Der Tag entfällt bei allen vier Märkten ohne Fortschreibung. Die Tageswerte bilden unterschiedliche Uhrzeiten ab. Die Modellrechnung ist nicht zu diesen Kursen synchron ausführbar.

Am ersten gemeinsamen Handelstag des Monats endet die Beobachtung zwei gemeinsame Handelstage zuvor. Die alternative Prüfung verzögert das Signal um einen weiteren Tag. Berechnung je Markt aus 21 Preisen. Der Durchschnitt der 20 absoluten einfachen Renditen wird durch die modellierten Hin- und Rückkosten auf 250 USD geteilt. Pro Seite gelten für BTC 10 Basispunkte, für ETFs 3 Basispunkte zuzüglich 0,35 USD. Das ergibt bei 250 USD insgesamt 0,20 % bzw. 0,34 %. Es sind Modellannahmen aus RE134. Die Kennzahl misst Bewegung in beide Richtungen. Gewinne, Liquidität und eine günstige Richtung sind dadurch nicht garantiert.

## 21–30 · Marktvergleich

[Marktdaten](markets.csv) für 2016–2019 und 2020 bis November 2026. Volatilität ist die Standardabweichung der gemeinsamen Intervallrenditen mal Wurzel aus 252. Die Kursänderung vor Kosten ist kumuliert. Die nachfolgende Bewegung misst je Monat die mittlere absolute Änderung zwischen erstem und letztem gemeinsamen Tageswert innerhalb des Monats. Die Monatsmittel sind gleich gewichtet.

| 2020 bis November 2026 | Volatilität p.a. | Ø Verhältnis | Ø nachfolgende Bewegung pro Intervall | Führende Monate |
|---|---:|---:|---:|---:|
| BTC | 59,66 % | 12,70 | 2,55 % | 83 |
| QQQ | 25,21 % | 3,24 | 1,12 % | 0 |
| GLD | 18,82 % | 2,43 | 0,84 % | 0 |
| SPY | 20,15 % | 2,43 | 0,84 % | 0 |

## 31–40 · Kapitalverteilung

[Monatsprotokoll](monthly.csv) mit Signalzeitpunkt und Kosten. Pro Fenster 1.000 USD Startwert. Monatlich 25 % pro Markt oder 40 % im führenden Markt und je 20 % in den übrigen. Gleichstand alphabetisch. Bruchstücke erlaubt. Die Kosten auf tatsächliche Änderungen inklusive fixer Orderanteile werden vor der Verteilung vom Kapital abgezogen. Verkauf am letzten gemeinsamen Tageswert inklusive Verkaufskosten. Keine Verzinsung, Steuern, Kreditaufnahme oder zusätzliche Währungsumrechnung.

| Basisfall | Netto gleich | Netto Scanner | Rückgang gleich | Rückgang Scanner |
|---|---:|---:|---:|---:|
| 2016–2019 | +2.841,49 USD | +5.340,92 USD | 32,49 % | 42,17 % |
| 2020–Nov. 2026 | +3.346,32 USD | +4.490,74 USD | 39,33 % | 48,92 % |

**Zusatzkontrolle nach Sichtung der Konzentration.** Als Diagnose außerhalb der Vorabentscheidung wurde monatlich auf 40 % BTC und jeweils 20 % in den ETFs zurückgesetzt. Früh bringt der Scanner gegenüber dieser Kontrolle im Basisfall 543,33 USD mehr. Nur ein Monat hatte ein anderes Zielgewicht. Mit einem zusätzlichen Tag Verzögerung verschwindet der Unterschied. Spät sind die Gewichte bei beiden Verzögerungen stets identisch.

## 41–50 · Robustheit

[Acht Vergleiche](scores.csv) über zwei Entwicklungsfenster, einfache und doppelte Kosten und zwei Verzögerungen. Die Monatsdifferenzen der Nettorendite wurden paarweise 10.000-mal mit Zurücklegen gezogen, Startwert 2101. Die 2,5- und 97,5-Perzentile stehen in Prozentpunkten pro Monat. Der Basisfall im jüngeren Fenster reicht von −0,07 bis +1,00. Abhängigkeiten über Monatsgrenzen können die Aussagekraft einschränken. Der Stresstest entfernt die fünf besten positiven Monatsgewinne in USD ohne Neuskalierung der übrigen Monate.

In allen acht Fällen ist das Netto höher als bei Gleichgewichtung. In keinem Fall bleibt der maximale Rückgang unter 15 %. Im jüngeren Fenster ist die untere Intervallgrenze durchgehend negativ. Früh fällt bei doppelten Kosten und zusätzlicher Verzögerung das Netto ohne die fünf besten Monate auf −10,16 USD. Der Scanner ist daher als historische Beschreibung nutzbar. Eine Kapitalsteuerung ist nicht freigegeben.

## Reproduktion

Python 3.11 mit NumPy, pandas und PyArrow im Modulordner. DATA enthält die archivierten prices.parquet und coinbase.csv aus RE131–140. RE_COMBINED verweist auf combined.csv aus RE141–150. Die historischen Eingaben werden anhand ihrer Prüfsummen kontrolliert. Private Betriebsdaten gehören nicht zum historischen Wiederholungslauf.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```

[Claude #2971](https://github.com/Achi1984/meridian/actions/runs/52108816190) prüft 2.096 Scannerwerte. [Copilot #2973](https://github.com/Achi1984/meridian/pull/2973) kontrolliert 1.596 Kostenabrechnungen einschließlich der Zusatzkontrolle. Die Gegenrechnungen verwenden dieselben historischen Eingaben.
