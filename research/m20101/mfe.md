# M20.111–113 · Wie häufig lagen spätere Verlierer im Plus?

Die unveränderte Rotation aus [#2939](https://github.com/Achi1984/meridian/pull/2939) enthält 430 Einstiege. Bei 14 Basispunkten je Seite schließen 210 im Verlust. **149 dieser 210 lagen vorher netto im Plus, 70 erreichten mindestens 1 % des ursprünglichen Einstiegsnominals.** Bei 7 Basispunkten lagen 155 von 201 Verlierern zwischenzeitlich im Plus, 80 erreichten mindestens 1 %. Beide Rechnungen bewerten dieselben Einstiege. Die Kostenstufen werden getrennt gezählt.

| Zeitraum bei 14 bp je Seite | Einstiege | Verluste | Vorher positiv | Vorher mindestens +1 % |
|---|---:|---:|---:|---:|
| 2022 ab 29.01. | 85 | 49 | 37 | 14 |
| 2023 | 96 | 54 | 36 | 20 |
| 2024 ab 29.01. | 114 | 48 | 33 | 20 |
| 2025 | 74 | 31 | 22 | 12 |
| 2026 bis 30.11. | 61 | 28 | 21 | 4 |

Der Ausstiegstest betrifft nur die Longs außerhalb von ALGO. Über beide Fenster waren bei 14 bp 121 von 158 späteren Long-Verlierern im Plus, 62 erreichten die 1-%-Grenze. Unter den 16 Long-Verlierern des Jahres 2026 lagen zwar 13 zuvor im Plus, aber nur einer erreichte die Grenze. Sein Endverlust betrug 0,64 USDT. Das begrenzt den Spielraum für die Gewinnsicherung im jüngsten Zeitraum. Auch Gewinner können vorzeitig ausgestoppt werden.

## Berechnung

Je Einstieg werden alle Teilverkäufe als eine Position ausgewertet. Das 15-Minuten-Raster umfasst nur Zeitpunkte nach dem Einstieg und vor dem letzten Verkauf. Für jedes noch offene Teilstück zählt der modellierte Verkaufswert am Eröffnungskurs einschließlich beider Kostenseiten und des bis dahin angefallenen Funding. Ab einem Teilverkauf bleibt dessen realisierter Nettobeitrag fest. Erst die Summe aller Teilstücke wird maximiert. Der Nenner für 1 % ist das gesamte ursprüngliche Nominal der Position. Sämtliche Schlussbuchungen stimmen bis auf 0,000001 USDT mit dem Journal überein.

Alle 430 Einstiege haben Zwischenbewertungen. Der einzige fehlende Rasterpunkt je Kostenstufe betrifft einen ALGO-Gewinner 2022. Kursspitzen zwischen Rasterpunkten bleiben unbekannt. Die rückblickende Auswahl nach endgültigem Verlust und das beobachtete Maximum sind Diagnosewerte. Daraus ergibt sich kein erzielbarer Verkaufskurs. Die Spalte loss_net_after_one_pct in [mfe.csv](mfe.csv) summiert die tatsächlichen simulierten Endverluste der betreffenden Teilgruppe. Jahreszeilen folgen dem Einstiegsjahr. Die Kategorien rotation, algo und long überlappen sich, ebenso Jahre, Zeitfenster und Gesamtwerte.

## Wiederholung

Im Modulordner mit den ursprünglichen M19-Modulen unter OLD, dem lokalen historischen Archiv DATA, dem unveränderten fixed.csv aus M20.61–80 unter FIXED und vorhandenem Ausgabeverzeichnis OUT. Die Datei mfedetail.csv im Ausgabeverzeichnis enthält eine Zeile je Einstieg und Kostenstufe.

```sh
export PYTHONPATH=../m20:../m20next:../m2061:../m2081:$OLD
python -m unittest test_mfe
python mfe.py "$DATA" "$FIXED" "$OUT"
diff -u mfe.csv "$OUT/mfe.csv"
```
