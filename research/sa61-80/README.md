# SA61–80 · Was ist der Preis der Risikoreduktion?

Stand 01.01.2027, Auftrag #3463. Historische Diagnose auf bekannten Daten. Zwei Zeiträume mit jeweils zwei Kosten- und zwei Verzögerungsannahmen ergeben acht verbundene Vergleiche. Keine Parameterwahl, kein neuer unabhängiger Test.

## SA61–65 und SA79

1.000 USD pro Lauf. RE81 hält SPY, QQQ und GLD mit jährlicher Gleichgewichtung. Die Modellkurven enthalten interne Kosten. Die zusätzliche Umschichtung kostet je nach Fall 10 oder 25 Basispunkte je gehandeltem Dollar. Die passive Hälfte startet inklusive Kaufkosten mit 500 USD, die übrigen 500 USD bleiben unverzinst. Kein Zurücksetzen auf 50 %. Am Ende wird verkauft. Die Gegenrechnung prüft Kauf und Verkauf direkt aus den Endpunkten sowie alle acht Rangfolgen.

| Modell im Basisfall mit einer Sitzung Verzögerung, 01.05.2020 bis 30.11.2026 | pro Jahr | größte Verlustspitze | jährliche Schwankung |
|---|---:|---:|---:|
| RE134 mit 5 % Ziel | 6,92 % | 7,59 % | 5,30 % |
| RE81 mit 5 % Ziel | 6,21 % | 7,92 % | 5,43 % |
| RE81 vollständig | 16,85 % | 23,08 % | 15,38 % |
| RE81 zur Hälfte | 10,19 % | 13,98 % | 9,84 % |
| Cash | 0 % | 0 % | 0 % |

## SA66–70

Neun abgeschlossene ALGO-120-Papertrades bis 09:45 UTC bringen 68,42 USDT. Mit 14 statt 7 Basispunkten je Seite bleiben 55,76 USDT, nach Weglassen der drei besten unter Stress 0,29 USDT. BTC Fib 15m bis 09:52:31 UTC hat 26 geschlossene Demo-Trades und zwölf ungefüllte Fälle. Aus 1,0553 USDC werden bei doppelten Gebühren 0,9295 und ohne die drei besten −0,0011 USDC. Finanzierung bleibt jeweils gleich. Bei Fib sind Ausführungspreise unverändert, zusätzliche Slippage ist unbekannt. Das Weglassen ist eine Konzentrationsdiagnose. Es simuliert keine neue Reihenfolge von Trades.

## SA71–78 und SA80

[Studien, Foren und Gegenargumente](research71.md). RE134 bleibt erster defensiver Prüfkandidat. Bei gleichem Schwankungsziel ist die Jahresrendite in 8/8 Fällen höher und der Rückgang in 7/8 geringer. Gegen die volle Anlage gewinnt RE134 bei Rendite nie, gegen die Hälfte nur 4/8 im frühen Zeitraum. Beide passiven Anlagen schwanken stärker. Der frühere Befund aus #3462 zur Abhängigkeit von ruhigen Aufwärtstrends bleibt relevant. ALGO 120 weiter beobachten. MT braucht belastbare Kontraktwechsel und Finanzierung. Fib erhält keine höhere Priorität. Keine Aktivierung, Archivierung oder Betriebsänderung.

## Nachrechnen

Aus diesem Ordner in einem Klon mit den historischen Objekten, Python 3.11+, pandas und NumPy. Die erzeugten Eingaben sind lokale Kopien.

```sh
export PYTHONPATH=../sa01-20
git show ebcc356fabcc8023e0045d1e49bb78a7d7af654f:research/ts61/daily.csv.gz > daily.csv.gz
git show 4dd2d4d6ff9054db0f3be5935761d485cd869bf5:research/ts51/data/exits.csv > exits.csv
cp ../sa01-20/re_result.csv .
python passive61.py
python cost66.py > cost66.json
python -m unittest discover
```
