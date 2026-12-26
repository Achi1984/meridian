# M19.49–58 · ALGO früher verkaufen oder länger halten?

**Keinen automatischen Frühausstieg übernehmen.** Bei 20 Minuten sank der maximale Rückgang von 21,43 auf 18,36 %, der Kontogewinn aber ebenfalls um 54,21 USDT. Die bedingte Verlängerung auf acht Stunden ist eine Vergleichsvariante. 2026 lag sie 152,57 USDT hinter dem Vierstundenkonto. 2027 bleibt gesperrt.

[Vorabplan #2630](https://github.com/Achi1984/meridian/issues/2630) · [Einzelvergleich](review.csv) · [46 Konten](accounts.csv) · [Jahresergebnisse](annual.csv) · [Minutenfenster](panels.csv) · [Gruppen](groups.csv)

## M19.49–50 · Die Kosten einer frühen Entscheidung

Dieselben 123 historischen OKX-ALGO-Signale wie in [M19.39](../m195/README.md), 26.02.2022 bis einschließlich 20.12.2026 UTC. 115 Basistrades, acht blockierte Signale. Die folgenden Medianwerte beziehen sich auf später realisierte Ergebnisse beim sofortigen Einstieg und Ausstieg nach vier Stunden. Groß bedeutet mindestens 2 % des eingesetzten Nominals netto. Die Gruppen sind nur rückblickend bekannt.

| Minute | Änderung bei 23 großen Gewinnen | Bei 48 Verlusten | Vorzeitig beendete große Gewinner | Vorzeitig beendete Verlierer | Eigenes Konto netto |
|---|---:|---:|---:|---:|---:|
| 10 | +0,252 % | −0,300 % | 10 | 27 | +84,86 |
| 15 | +0,333 % | −0,279 % | 6 | 20 | +174,07 |
| 20 | +0,473 % | −0,414 % | 3 | 21 | +517,85 |
| 30 | +0,373 % | −0,407 % | 8 | 20 | −23,53 |

Jede Zeile prüft einmalig, ob der Minutenschluss unter dem Einstieg und höchstens auf dem Schluss von vor fünf Minuten liegt. Verkauf zum nächsten Minutenbeginn. Die vier Zeitpunkte sind getrennte Strategien. 20 Minuten war der Haupttest.

Bei gleicher Positionsgröße und identischen 115 Einstiegen änderte der Haupttest 35 Ausstiege. Bei 21 späteren Verlierern verbesserte sich das Ergebnis in 13 Fällen. Die gesamte Verlustgruppe gewann 265,60 USDT hinzu. Die 14 betroffenen Gewinner büßten 327,01 USDT ein. Zusammen −61,41 USDT. Mit drei nachrückenden Signalen und neu berechneten Einsätzen blieben −54,21 USDT Differenz zum Ausgangskonto. Die Spalten delta in review.csv verwenden die ursprünglichen Einsätze. Die Spalten account zeigen die neu simulierten Konten, Leerfelder ausgelassene Trades. Zeiten stehen in UTC.

## M19.51–56 · Was die Zusatzregeln bewirken

Jedes Konto startet mit 1.000 USDT, ein Platz, je Einstieg höchstens 1.000 USDT und höchstens verfügbares Kapital. Der Rückgang misst den Verlust vom bisherigen Höchststand an Minuteneröffnungen inklusive Abschluss. Er kann intraminütige Risiken unterschätzen. Alle Geldbeträge in USDT nach Funding und 7 bzw. 14 Basispunkten je Seite inklusive modellierter Slippage. Die letzte Spalte zieht bei 14 bp die fünf besten positiven ISO-Einstiegswochen ab. Kein erneuter Kontolauf bei rechnerischem Abzug. no3 in der CSV entfernt separat die drei besten positiven Abschlüsse.

| Regel | Trades | Netto 7 bp | Rückgang | Netto 14 bp | 14 bp ohne Top 5 Wochen |
|---|---:|---:|---:|---:|---:|
| Sofort, 4 h (base) | 115 | +572,07 | 21,43 % | +406,24 | −149,16 |
| Nach 5 min, Ende bei 240 (wait) | 115 | +650,83 | 17,15 % | +484,43 | −49,12 |
| Schwäche nach 20 min (e20) | 118 | +517,85 | 18,36 % | +346,96 | −75,70 |
| Zusätzlich Käuferanteil ≤ 50 % (no_buy) | 118 | +581,46 | 18,59 % | +410,95 | −22,64 |
| Zusätzlich kein Rückgang der Verkäufe (persistent) | 116 | +528,80 | 17,42 % | +360,46 | −124,77 |
| Bedingt bis 8 h (extend) | 112 | +815,42 | 18,01 % | +657,31 | −55,85 |
| Fest 8 h (fixed8) | 111 | +823,43 | 22,33 % | +667,35 | −196,48 |
| Dynamische Gewinnsicherung (protect) | 121 | +87,44 | 24,36 % | −83,85 | −336,07 |
| Halber Verkauf (half) | 115 | +355,82 | 22,31 % | +190,43 | −211,51 |
| Nach 5 min und Frühausstieg (delay) | 116 | +462,34 | 19,46 % | +293,20 | −106,08 |

- **M19.51–52** · [Binance-Kaufdruck](FLOW.md) am Perpetual und am Spotmarkt. Bis Minute 20 überwogen aggressive Käufer bei 58 bzw. 51 von 123 Signalen. Bei 51 fiel die Verkaufsmenge am Perpetual gegenüber den fünf Minuten davor. Die beiden separaten Zusatzregeln verwenden nur das Perpetual. Bei no_buy betrug der Vorteil auf identischen Einstiegen −1,78 USDT. Erst mit veränderter Belegung und Positionsgröße entstand ein Kontovorteil von +9,39. Spot ist diagnostisch.
- **M19.53** · Nur wenn der Schluss nach vier Stunden sowohl über dem Einstieg als auch über dem Schluss nach 210 Minuten lag, blieb die Position bis Minute 480 offen. Auf dem eigenen Konto wurden 44 von 112 Positionen verlängert. Der Vergleich mit festen acht Stunden ergänzt den Vorabplan. Die nächste Minute mit Umsatz ersetzt umsatzlose Ausstiege wie in der Sensitivität von M19.39.
- **M19.54–55** · Ab Minute 30 alle fünf Minuten bis 235 verkaufen, sobald der Kurs über dem Einstieg steht und nach einem positiven Fünfminutenabschnitt nicht mehr steigt. Alternativ die Hälfte verkaufen, Rest bis 240 halten. Eine halbe Position blockiert den Platz weiter. Der Vollverkauf erhöhte die Zahl positiver Trades auf 80, beendete aber alle 23 ursprünglichen großen Gewinner vorzeitig. Ein positiver Bruttokurs deckt die Kosten nicht zwingend.
- **M19.56** · Bei Einstieg nach fünf Minuten gilt der neue Einstiegskurs. Vergleich des Schlusses nach 25 mit dem nach 20 Minuten. Das reguläre Ende bleibt Minute 240. Das Konto verlor gegenüber einfachem Warten 188,48 USDT an Gewinn.

## M19.57 · Jahresbeiträge und Unsicherheit

| Einstiegsjahr | 4 h | 20-Minuten-Regel | 4 bis 8 h | Feste 8 h |
|---|---:|---:|---:|---:|
| 2022 ab Februar | −98,83 | −67,15 | +126,61 | +168,43 |
| 2023 | −38,98 | −53,31 | −42,40 | +10,25 |
| 2024 | +280,19 | +291,46 | +319,22 | +284,93 |
| 2025 | +356,61 | +328,41 | +491,48 | +549,52 |
| 2026 bis 20.12. | +73,08 | +18,43 | −79,49 | −189,69 |

7 bp, keine Jahresneustarts. Bei einer zusätzlichen Minute Reaktionszeit für bedingte Verkäufe ergaben sich +535,01 bei e20 und +820,71 bei extend. Der geplante Achtstundenausstieg bleibt dabei fest. In accounts.csv beziehen sich changed, winner_cut, large_cut und loss_cut auf geänderte erste Ausstiegszeiten der jeweiligen Kontrolle, einschließlich Verlängerungen. Für delay gilt wait als Kontrolle. added und skipped zählen neu belegte bzw. entfallende Einstiege.

[Ergänzende Blockanalyse](bootstrap.csv) aller 123 Signale, je 1.000 USDT unabhängig von Platz und Kontostand, 7 bp. 20.000 Wiederholungen mit 28-Tage-Kalenderblöcken ab 01.01.2021, Seed 2630. Die bedingte Verlängerung ergab gegenüber vier Stunden im Mittel +1,41 USDT je Signal. Das 95-%-Perzentilintervall reicht von −2,17 bis +5,09. Alle fünf explorativen Intervalle enthalten null. Mehrere Varianten, wenige Jahre, überlappende Signale und vorbekannte Daten begrenzen die Aussagekraft. Kein unabhängiger Zukunftstest.

## M19.58 · Gegenrechnung

[Claude #2631](https://github.com/Achi1984/meridian/issues/2631) reproduzierte sieben Entscheidungsregeln auf allen 123 Pfaden. Die unabhängige Abrechnung mit der früheren Claude-Referenz #2609 bestätigte alle 5.352 Abschlüsse einschließlich Teilausstiegen und Funding. Funding wird wie zuvor an nominalen Terminen nach Einstieg bis einschließlich Ausstieg gebucht. Preise zum Minutenbeginn und sofort vorliegende Börsendaten bleiben Annahmen. Die Gegenrechnung prüft weder die tatsächliche Ausführbarkeit noch einen künftigen Vorteil. GitHub verweigerte die Copilot-Zuweisung #2632. Ein separater Codex-Agent übernahm die Abrechnungsprüfung.

Reproduktion aus diesem Ordner vor 2027 (Wien) mit den [Vorgängerdaten](../m195/README.md), den beiden unabhängigen Verzeichnissen m19_reference und m196_reference unter /tmp/ref/scripts und Python mit NumPy. Das vollständige Journal entsteht lokal. panels.csv verwendet Unix-Millisekunden und Bruchteile für Kursänderungen und Käuferanteile.

```sh
export PYTHONPATH=/tmp/ref
python -B -m unittest -q
python -B -m unittest discover -s /tmp/ref/scripts/m196_reference -q
python -B flow.py /tmp/m194
python -B exits.py /tmp/m194 /tmp/m195/paths /tmp/m196out
for f in accounts annual bootstrap groups panels review; do cmp "$f.csv" "/tmp/m196out/$f.csv" || exit 1; done
```
