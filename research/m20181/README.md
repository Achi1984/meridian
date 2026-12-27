# M20.181–200 · Marktbewegung und Handelskosten

**Die neue Einstiegsregel und die passiven Limits bleiben im Forschungszweig.** Die geringeren Kursbewegungen 2026 erklären einen Teil der niedrigeren Bruttogewinne. Die Kosten verbrauchten einen größeren Anteil davon. Der Filter brachte 2026 einen Vorteil bei nur vier ausgewählten Trades. Im gesamten OKX-Fenster kostete er Ertrag. Keine neue Regel erfüllt den [Prüfplan #2965](https://github.com/Achi1984/meridian/issues/2965). Datenende 30.11.2026 UTC, 2027 gesperrt.

## 181–185 · Bewegung vor und nach dem Einstieg

Jeweils Februar bis November ohne Schalttag. Die 150 abgeschlossenen OKX-Longs in ADA, DOGE, ETH, SOL und XRP stammen aus [M20.161](../m20161/README.md). Je 100 USDT Nominal, reguläres Ende nach 24 Stunden. Die Tabelle zeigt arithmetische Mittel. Die letzte Spalte verwendet doppelte Modellkosten von 14 Basispunkten je Seite einschließlich des gesondert verbuchten Fundings im Netto.

| Jahr | Trades | Volatilität vorher | Volatilität danach | Höchste Bewegung | Tiefste Bewegung | Brutto am Ende | Netto je Trade |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2024 | 77 | 6,51 % | 6,58 % | +5,33 % | −3,54 % | +1,79 % | +1,458 USDT |
| 2025 | 41 | 6,18 % | 5,53 % | +4,37 % | −3,48 % | +1,01 % | +0,712 USDT |
| 2026 | 32 | 2,92 % | 3,08 % | +2,27 % | −1,67 % | +0,30 % | +0,016 USDT |

[Messwerte](movement181.csv) einschließlich Mediane. Volatilität ist die Wurzel der Summe von 96 quadrierten Viertelstunden-Logrenditen, ohne Annualisierung. Das vorherige Fenster endet 15 Minuten vor dem Einstieg. Das nachfolgende beginnt zum Einstieg. Höchste und tiefste Bewegung beziehen sich auf die 96 folgenden Eröffnungskurse relativ zum Einstieg. Die Extremwerte sind rückblickende Beschreibungen. Zwischen den Beobachtungen können größere Bewegungen aufgetreten sein. Die Erhebung umfasst ausschließlich die bisherigen Signale. Sie beschreibt keinen allgemeinen Markttrend.

## 186–190 · Kann die jüngste Rendite die Kosten decken?

Nur wenn das arithmetische Mittel der letzten 20 nicht überlappenden 24-Stunden-Renditen des jeweiligen Perpetuals die veranschlagten Kosten beider Seiten übersteigt, bleibt der Einstieg erhalten. Der jüngste Preis liegt 15 Minuten vor dem Einstieg. Kein künftiges Funding und keine nachträgliche Auswahl des Zeitfensters. Fehlende Preise sperren den Einstieg. Alle benötigten Preisfolgen waren vollständig. Der Filter misst die jüngste Richtung des Kurses. Er liefert keine kalibrierte Prognose der Rendite nach einem Signal.

| Jahr bei 14 bp je Seite | Zugelassen | Verluste vermieden | Gewinner verpasst | Alle netto | Mit Filter netto |
|---|---:|---:|---:|---:|---:|
| 2024 | 37/77 | 17 | 23 | 112,24 | 96,67 |
| 2025 | 18/41 | 10 | 13 | 29,20 | 20,65 |
| 2026 | 4/32 | 12 | 16 | 0,50 | 9,46 |

[Summen je Kostenstufe](hurdle186.csv) in USDT bei 100 USDT je Einstieg, keine Kontorenditen. Die Zeilen early und OKX umfassen die gesamten Fenster. Bei 14 bp steigt auf OKX das mittlere Netto der zugelassenen Trades auf 2,40 USDT, aber das Gesamtnetto sinkt um 19,60 USDT. Es rücken keine anderen Trades nach.

## 191–195 · Passive Ausführung

[Maker-Szenarien](maker191.md). Bei 39 von 150 Einstiegen unterschritt das erste Viertelstundentief ein nach der Modellregel zulässiges Limit. Weder Auftragseingang noch Warteschlange und tatsächliche Ausführungen sind bekannt. Für die zehn betreffenden Einstiege 2026 hätte der Limitpreis zusammen nur 0,22 USDT gegenüber dem normalen Kauf derselben Auswahl gebracht. Die spätere Unterschreitung lässt sich beim Einstieg nicht als Auswahlregel nutzen.

## 196–199 · Gemeinsame Bewertung

[Alle 16 Fälle](final196.csv). Eigenständige Simulationen mit 1.000 USDT je Fenster einschließlich ALGO, Funding und nach jedem Verkauf aktualisierten Kontoständen. Die drei Referenzen stammen aus [M20.141](../m20141/scores.csv). Die neue Regel betrifft nur Nicht-ALGO-Longs des Ausgangspaars. Alle Varianten werden hier gegenüber fixed beurteilt. Positives Funding bedeutet Gutschrift.

| Bei 14 bp je Seite | Früh netto | Früh maximaler Rückgang | Spät netto | Spät maximaler Rückgang |
|---|---:|---:|---:|---:|
| Ausgangspaar | −84,04 | 22,40 % | 975,10 | 11,11 % |
| Defensiv | 33,44 | 10,59 % | 732,20 | 8,74 % |
| Defensiv mit Cash unter BTC-SMA200 | 75,26 | 10,24 % | 732,72 | 8,74 % |
| Neue Kostenregel | 43,50 | 15,58 % | 926,16 | 9,97 % |

Früh reicht vom 29.01.2022 bis 31.12.2023, spät vom 29.01.2024 bis 30.11.2026 UTC. Die Nicht-ALGO-Longs wechseln von Binance zu OKX. Rückgänge berücksichtigen offene Positionen auf dem 15-Minuten-Raster. Früh fehlt ein Bewertungspunkt. Ohne die fünf besten positiven UTC-ISO-Verkaufswochen bleiben der neuen Regel früh −265,11 USDT, ohne die fünf besten positiven Einstiege −272,80 USDT. Die Abzüge erfolgen getrennt, ohne die übrigen Positionen neu zu dimensionieren. Zeitgleiche ALGO-Buchungen und Teilverkäufe eines Einstiegs zählen zusammen.

Für eine Freigabe müssen in beiden Fenstern und bei 7 sowie 14 bp je Seite das Netto positiv und höher als bei fixed, beide Stresswerte positiv und der maximale Rückgang unter 15 % sein. Früh scheitern alle am Wochenstress. Spät erreicht keine der Alternativen den Ertrag des Ausgangspaars.

## 200 · Abschluss von M20

- [Bestandsaufnahme](../m20/README.md) und [Kapitalsteuerung](../m20next/README.md) zeigen Grenzen der Ausführungsdaten und eine gemeinsame ALGO-Position von zeitweise fast 75 % des Startkapitals. Das Ausgangspaar dient als Vergleichsmaßstab.
- [Kapitalgrenzen](../m2061/README.md) und [Marktbreite](../m2081/README.md) reduzierten einzelne Risiken. Die Abhängigkeit von wenigen guten Wochen blieb bestehen.
- [Gewinnsicherung](../m20101/README.md) und [Teilverkäufe](../m20121/README.md) kosteten bei den späteren Erholungen zu viel Ertrag.
- [Einstiegsfilter](../m20141/README.md) und [Rückgang der Rotation](../m20161/README.md) erklären, weshalb die Trefferquote allein die Wirtschaftlichkeit unzureichend beschreibt. Ein dauerhafter Strukturbruch ist nicht belegt.

Beide Fenster sind bekannte Entwicklungsdaten. Keine Aktivierung. Als Nächstes würden zeitgleiche Orderbuchstände, Zeitstempel von Auftrag und Bestätigung, tatsächliche Teilausführungen und Stornierungen die größte offene Frage bei Maker-Orders beantworten. In diesem Block wurde keine Datenerfassung gestartet.

## Reproduktion

Python 3.11 im Modulordner. Absolute Umgebungsvariablen setzen. OLD enthält die ursprünglichen M19-Module, DATA die historischen Archive, INPUT und BTC die input.json und btc.csv aus #2934, PREV die temporären fixed-Handelslisten aus #2949. Die archivierten Kursdaten werden lokal benötigt.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```

[Claude #2966](https://github.com/Achi1984/meridian/actions/runs/52106247569) prüft 322 Signale bei beiden Kostenstufen mit exakter Bruchrechnung. [Copilot #2968](https://github.com/Achi1984/meridian/pull/2968) berechnet die Grenzen für 168 Ausführungsszenarien unabhängig. Beide Gegenrechnungen prüfen die Berechnung auf denselben Eingaben.
