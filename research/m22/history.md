# M22.11–20 · Historische Rangliste

**Kein Kandidat erfüllt seine Kriterien durchgehend.** Die [Gesamttabelle](history.csv) enthält 93 Einträge in sieben Gruppen, einschließlich drei gesondert ausgewiesener M21-Kontrollen. Die 720 Fälle nutzen teilweise dieselben Kurse und Signale. Sie sind keine unabhängigen Versuche. Datenende ist der 30. November 2026. Die Auswertung liest weder Paperkonten noch Daten aus 2027.

| Gruppe | Einträge | Erster im Gruppenvergleich | Schwächster Wert | Größter Rückgang | Einschränkung |
|---|---:|---|---:|---:|---|
| RE | 51 | RE141 | Calmar 0,915 | 10,11 % | Volle Reserveverzinsung unterstellt |
| M20 | 24 | defensive_veto | +99,15 USDT netto | 9,44 % | −105,87 USDT ohne fünf beste Wochen |
| M21 Scanner | 2 | scanner40 | 27,22 % p.a. | 49,21 % | 0/8 bestanden |
| M21 Trend | 5 | strength | 50,75 % p.a. | 72,67 % | 0/8 bestanden |
| M21 Kern | 2 | core_cash | 5,53 % p.a. | 6,57 % | 0/8 bestanden |
| M21 Mischung | 7 | cap | 9,48 % p.a. | 12,60 % | 4/16 bestanden |
| M21 mit Zins | 2 | base_yield | 9,72 % p.a. | 13,71 % | 4/16 bestanden, Zins modelliert |

Beim Monatslimit und beim unveränderten Mix bestehen jeweils vier Fälle. Den Ausschlag für das Limit gibt der niedrigste Calmar von 0,753 gegenüber 0,678. Das Limit erzielt nur in vier von 16 direkten Vergleichen mehr Endkapital als der Mix. Die Rangfolge allein begründet keinen Wechsel.

## Vergleichsregeln

[RE und M20](../m21/rank.md) behalten ihre archivierten Ränge nach dem niedrigsten Calmar bzw. niedrigsten Netto. RE beginnt 2015, M20 im Januar 2022. M20 wertet in USDT auf einem 15-Minuten-Raster aus, RE und M21 in USD. RE134 ist in RE und M21 mit verschiedenen Kalendern vertreten. Die Stressgröße dieser beiden älteren Reihen entfernt fünf positive Gewinnwochen. M21 entfernt fünf positive Gewinnmonate. Leere Felder stehen für fehlende oder nicht anwendbare Werte.

M21 nutzt 1.000 USD, 2016–2019 und 2020 bis November 2026, einfache und doppelte Kosten sowie zwei Signalabstände. Die getrennte Wahl der Kerneröffnung erweitert das Raster von acht auf 16 Fälle. Rangfolge innerhalb jeder M21-Gruppe nach Zahl bestandener Fälle, dann niedrigstem Calmar, dann Modellname. Der Calmar wird je Fall aus geometrischer Jahresrendite geteilt durch maximalen Rückgang berechnet. Spaltenextreme können aus verschiedenen Fällen stammen.

- [Scanner](../m21/scores.csv) verlangt einen Nettovorsprung gegenüber Gleichgewichtung. Die statische BTC-Kontrolle hat kein vollständiges Stressprotokoll.
- [Trend und Kern](../m2151/scores.csv) verlangen mindestens 12 % jährlich und vergleichen gegen Gleichgewichtung bzw. RE134.
- [Ausführungsvarianten](../m21101/scores.csv) und [Konzentrationsregeln](../m21151/scores.csv) nutzen dieselbe Renditehürde gegen RE134. Die Verzinsung des Satelliten wird getrennt ausgewiesen.
- Für sämtliche M21-Kandidaten gelten zusätzlich unter 15 % maximaler Rückgang, positives Netto ohne fünf beste Monate und eine positive untere 95-%-Grenze der mittleren monatlichen Renditedifferenz. Die Dreimonatsblockprüfung ist ergänzend. Die Kontrollen static40, equal und RE134 haben in M21 keinen Rang.

Der Abgleich prüft die acht gemeinsamen Fälle von mix und die 16 von day1 gegen base. Nur base bleibt im breiten Raster. Auch equal erscheint nach Abgleich der acht Scannerfälle einmal. Der Quellpfad in der Tabelle ist relativ zum Forschungsordner. Die eingefrorenen RE- und M20-Zeilen stammen aus [historical.csv](../m21/historical.csv). Die Prüfsummen aller fünf Eingabetabellen stehen in [rank22.py](rank22.py).

Im Modulordner mit Python 3.11 ausführen.

```sh
python -m unittest test_rank22
python rank22.py | diff -u history.csv -
```
