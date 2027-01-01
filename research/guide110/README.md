# Meridian · GT21–50, LF21–30, PF11–30

**Keine Änderung an den Handelsregeln.** Der frühe Ausstieg verbessert viele einzelne Verluste, kostet aber insgesamt 127,70 R. In BTC-Abwärtsphasen war der Preisbeitrag bereits vor Kosten negativ. Längere Umkehrpositionen und drei parallele Körbe lieferten im Mittel bzw. auf Kontoebene geringere Ergebnisse als die Referenzen.

- [GT21–40](GT110.md) erklärt die 1.990 ursprünglichen Abschlüsse. [GT41–50](GT41.md) trennt Informationen vor dem Einstieg von der rückblickenden Ausstiegsanalyse.
- [LF21–30](LF110.md) vergleicht 76 identische Einstiege. Bei 24 h gegenüber 12 h sind es −0,0815 R pro Position. Bei gleichem Gewicht je Einstiegstag kehrt sich das Vorzeichen um. Die 27 Tage reichen für keine belastbare Verlängerungsempfehlung.
- [PF11–30](PF110.md) vergleicht vier feste Modellaufteilungen bei 30 USDT Gesamtnominal, ohne Wiederanlage. Der ursprüngliche Test mit Wiederanlage bleibt als Kontrolle erhalten.

## BTC-Abwärtsphasen

Unter −2 % BTC-Veränderung in den vorangegangenen sieben Tagen. Die zehn Endbewertungen sind in der Gesamtrechnung aller Regime enthalten. Modellkosten je Seite 5 bp Gebühr und 3 bp Slippage.

| Beitrag in R | Long | Short | Zusammen |
|---|---:|---:|---:|
| Kursbewegung | −20,85 | −23,98 | −44,83 |
| Funding | −0,78 | −4,30 | −5,08 |
| Gebühren | −1,72 | −15,40 | −17,13 |
| Slippage | −1,03 | −9,24 | −10,28 |
| Netto | −24,39 | −52,92 | −77,30 |

203 der 797 Trades stoppten binnen 24 Stunden mit zusammen −203,29 R. Die übrigen 594 erbrachten +125,99 R. Die höhere absolute Short-Belastung betrifft 716 Short- gegenüber 81 Long-Trades. Pro Trade war Long mit −0,301 R schwächer als Short mit −0,074 R. Diese Zerlegung erklärt die Abrechnung. Sie belegt keine Ursache der Marktbewegung. R ist das geplante Anfangsrisiko pro Trade. Gleichzeitige Risiken und unterschiedliche Haltedauern schließen eine Interpretation als Kontorendite aus.

## Reproduktion

[Vorabfestlegung](PLAN.md) und [zusätzliche Ausstiegsdiagnose](EXTRA.md). Bekannte Binance-USD-M-Daten, festes Universum von 20 Märkten, keine unabhängigen Testdaten. [Archivlauf](https://github.com/Achi1984/meridian/actions/runs/53179428979) und [Ausstiegslauf](https://github.com/Achi1984/meridian/actions/runs/53179673937) verifizieren die ursprünglichen 60 Prüfsummen für 4h und Funding. months.json enthält die zusätzlichen Stundenarchive. Die zeitweiligen Workflows sind entfernt.

Im Ordner mit Python 3.12 ausführen.

```sh
python3 -m unittest -v test_gt110 test_confirm test_lf110 test_pf110
python3 gt110.py
python3 confirm.py
python3 early110.py
python3 lf110.py
python3 pf110.py
```

Die Ausgaben von confirm.py nennen Trades, enthaltene und ausgelassene ursprüngliche Frühstopps, Zahl und R der ausgelassenen Gewinner, Netto-R, Stress-R und Netto-R ohne zehn beste Trades. features.csv speichert getrennt das Signal und spätere Diagnosen. Die Filter verwenden nur die abgeschlossene Signalkerze und frühere Kerzen.

Optional die Referenzen aus [Copilot #3627](https://github.com/Achi1984/meridian/blob/433959e293a4a31fba4e712568c15876138ee14a/research/guide110-copilot/feature.py) und [Claude #3625](https://github.com/Achi1984/meridian/issues/3625) als feature.py und parts.py in einer Arbeitskopie ablegen und python3 cross110.py starten.

Zum Neuaufbau aus öffentlichen Archiven in einer Arbeitskopie mit Internetzugang zunächst source110.py mit den sechs Argumenten 0 bis 5 getrennt aufrufen und Standardausgabe jeweils in src0 bis src5 speichern. Danach python3 prepare110.py src[0-5] ausführen. Für die Zusatzauswertung extra110.py analog mit 0 bis 5 aufrufen und die Ausgaben ex0 bis ex5 an python3 early110.py ex[0-5] übergeben. Weder Prozesse noch Konten werden aktiviert.