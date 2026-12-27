# M20.51–55 · Offene Positionen und gemeinsame Risiken

Die feste 50/50-Aufteilung und die Gewichte bei Einstieg enthalten dieselben ALGO-Signale in beiden Teilkonten. Alle 34 frühen und 74 späten ALGO-Einstiege überschneiden sich. Mit Teilverkäufen ergeben sich 34 bzw. 80 übereinstimmende Ausgangsbuchungen. Im 1.000-USDT-Konto summiert sich das gleichzeitige ALGO-Einstiegsnominal bei 14 bp je Seite zeitweise auf 743,23 bzw. 748,85 USDT (fest) und 747,25 bzw. 748,85 USDT (dynamisch). Das sind Nominalbeträge, keine Verlustgrenzen.

| Zeitraum | bp je Seite | Fester DD realisiert | Fester DD mit offenen Positionen | Dynamischer DD realisiert | Dynamischer DD mit offenen Positionen |
|---|---:|---:|---:|---:|---:|
| 2022–23 | 7 | 17,64 % | 19,80 % | 17,19 % | 17,58 % |
| 2022–23 | 14 | 21,10 % | 22,40 % | 19,11 % | 19,51 % |
| 2024–Nov. 2026 | 7 | 7,53 % | 9,80 % | 7,25 % | 9,90 % |
| 2024–Nov. 2026 | 14 | 8,25 % | 11,11 % | 7,68 % | 10,41 % |

- 51/52 · Auf dem gemeinsamen 15-Minuten-Raster werden offene Long-Positionen am jeweiligen Perpetual-Eröffnungskurs mit modellierten Ein- und Ausstiegskosten und bis dahin angefallenem Funding bewertet. Verkaufserlöse zwischen Rasterpunkten fließen ab dem nächsten Rasterpunkt ein. Extremwerte dazwischen können fehlen. Bei fehlendem Zwischenkurs entfällt der gesamte Rasterpunkt (früh einmal je Szenario, spät nie). Fehlende Ein-, Ausstiegs-, Tageswechsel- oder Fundingkurse führen zum Abbruch. Alle Tagesendwerte verwenden den nächsten UTC-Tagesanfang und dürfen erst dann ausgewertet werden.
- 53/54 · Das Bucharchiv aus [#2783](https://github.com/Achi1984/meridian/pull/2783) umfasst nur Dezember 2026, außerhalb beider Zeiträume. Daher fehlt ein zeitgleicher Spread. Die Ausführungen sind simuliert. 7 und 14 bp je Seite gelten als pauschale Kosten inklusive Slippage. Die Spalten model_cost (positiver Abzug) und signed_funding (mit Vorzeichen) sind bereits in net enthalten. Der Eröffnungskurs beim Fundingtermin ersetzt den unbekannten exakten Markpreis. Keine Aussagen zu tatsächlichen Fills oder Liquidationssicherheit.
- 55 · Alle 1.100 Buchungen je Modell über beide Zeiträume und Kostenstufen wurden auf 0,000001 USDT genau zum Verkauf nachgerechnet. Das Archiv [#2829](https://github.com/Achi1984/meridian/pull/2829) enthält selbst nur offene Bewertungen für Carry und Kurssturz-Proxys. Hier werden die Kursquellen aus dem ursprünglichen M19-Replay genutzt.

## Wiederholung

M19-Module auf PYTHONPATH wie für extract.py. DATA enthält die historischen Archive m194/ALGO_bars.json und m195/paths (ALGO), die von historical185 geprüften Binance-Zipdateien (frühe Rotation) und m193/ETH.json bzw. m195transfer (späte OKX-Rotation). Preise und Funding werden nur für die historischen Handelsfenster vor Dezember 2026 bewertet.

```sh
python risk51.py "$DATA" /tmp/m20journal.csv /tmp/m20marks.csv | diff -u risk51.csv -
python risk51.py "$DATA" /tmp/m20dyn.csv /tmp/m20dynmarks.csv | diff -u risk51dyn.csv -
python -m unittest test_risk51
```
