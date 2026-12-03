# Fib 15m / Volumen-Daytrader Snapshot-Bericht

Der Offline-Bericht wertet `fib-demo.json` und `short-radar.json` aus demselben
versionierten Datenstand aus:

```sh
git show <voller-git-sha>:fib-demo.json > /tmp/fib-demo.json
git show <voller-git-sha>:short-radar.json > /tmp/short-radar.json
python3 scripts/research/fib_daytrader_snapshot.py \
  --revision <voller-git-sha> \
  --fib-demo /tmp/fib-demo.json \
  --short-radar /tmp/short-radar.json \
  --output /tmp/fib-daytrader.md
```

Die Ausgabe gruppiert Fib-Abschlüsse nach Exit-Fill und Daytrader-Ausführungen
nach jeweiligem Fill-Zeitpunkt, jeweils als Kalendertag in `Europe/Vienna`.
Fib-Netto verwendet das gespeicherte Ergebnis nach Gebühren inklusive Funding
in USDC. Daytrader summiert ausschließlich realisierte
`pnlBeforeFundingUSDT`-Ausführungen; offene Positionen und Funding werden nicht
eingerechnet. Ein vollständiger Daytrader-Trade wird dem Tag seines letzten
gespeicherten Ausstiegs zugeordnet, während die Ausführungen über ihre jeweiligen
Tage verteilt bleiben. Als Teilfüllung zählt ein Ausstieg mit einem gespeicherten
Positionsanteil unter 1; vollständige Einzelausstiege bleiben in der Fill-Abdeckung,
werden aber nicht als Teilfüllungen gezählt.

Der Fib-Bericht weist Teilfüllungen als nicht erfasst aus, weil das Fib-Journal
keine einzelne Fill-Liste enthält. Beim Daytrader zeigt der Bericht die im
Snapshot gespeicherten vollständigen Trades und Ausstiege, den kumulativen
`closedCount`, erkannte Journal-Kürzung und die offene Restmenge. Ein fehlender
PnL-Wert oder ein Tag ohne gespeichertes Ereignis wird nicht als Null interpretiert.
Die mit `git show` angegebenen Eingaben müssen beide vom angegebenen Commit stammen.
