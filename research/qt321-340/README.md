# QT321–340 · Wie viel bleibt bei sinkendem BTC-Open-Interest?

[Vorabregeln #3576](https://github.com/Achi1984/meridian/issues/3576) · [Konten](accounts.csv) · [Entscheidungen](ledger.csv) · [Teilgruppen](parts.csv)

**Entscheidung** · Keine Freigabe. Ein einziger Long-Korb vom 20. August 2026 trägt den gesamten positiven Saldo beider Vergleichsrechnungen. 2026 gehört zur bekannten Historie.

## QT321–325 · Abgrenzung

BTC81–90 liefert den unveränderten Korb der drei relativ stärksten Altcoins in Ausbruchsrichtung. BTC101–110 liefert die vor dem Einstieg messbaren Merkmale. Strikter Rückgang der offenen BTC-Kontrakte zwischen 00:05 und 00:15 UTC. Die frühe Rückkehr wird separat ausgewiesen. Weder der Ausgang nach 72 Stunden noch Liquidationscluster entscheiden über eine Position. Die Verfügbarkeit des 00:15-Werts vor 00:20 bleibt angenommen. Ein Ausfall am 26.06.2026 bleibt ausgeschlossen.

## QT326–330 · Vergleich bei fester 1-%-Margin

Vier Modellkonten mit jeweils 1.000 USDT, dreifaches Nominal, gleich aufgeteilt, Einstieg 00:20 UTC, 72 Stunden Haltedauer, historisches Funding und Markpreis-Stress wie BTC81. Gebühren und Slippage zusammen 11 oder 22 Basispunkte je Seite. Beträge in USDT für Januar bis November 2026.

| Fälle | Kosten | Anzahl | Endwert | Ohne besten Korb | Max. Rückgang nach Abschlüssen |
|---|---:|---:|---:|---:|---:|
| Alle | 11 | 37 | 1.008,88 | 997,17 | 0,75 % |
| OI fällt | 11 | 16 | 1.007,61 | 995,91 | 0,70 % |
| Alle | 22 | 37 | 1.006,41 | 994,81 | 0,79 % |
| OI fällt | 22 | 16 | 1.006,53 | 994,93 | 0,73 % |

Bei 11 Basispunkten und OI-Abbau ergeben getrennte Konten mit je acht Ereignissen Long +1,01 % und Short −0,25 %. Nur zwei Ereignisse insgesamt lagen um 00:15 wieder innerhalb der Grenze. Die Teilgruppen in parts.csv sind Diagnosen. side=0 fasst beide Richtungen zusammen.

## QT331–335 · Kelly

Unveränderte Regel aus QT261 und QT281. Auf alle bisher abgeschlossenen zulässigen Korbrenditen einschließlich ausgelassener Termine wird das empirische Logoptimum im Intervall [0,1] angewandt. Davon ein Viertel mal n/(n+30), maximal 1 % des Kontos für alle drei Positionen zusammen. Vor 30 Fällen oder bei nichtpositivem Mittel ist die Zuteilung null. Viermal 1.000 USDT Endwert ohne simulierte Käufe oder Verkäufe. Die unbeschränkte Stichprobe begann mit 37 Fällen aus 2025, das Mittel blieb vor jeder Entscheidung nichtpositiv. Bei sinkendem OI lagen zunächst 14 und vor dem letzten zulässigen Signal 29 vor. Die Mindestzahl wird erst mit dessen Abschluss erreicht.

## QT336–340 · Kontrolle

148 protokollierte Entscheidungen einschließlich Ausschlüssen. Die Spalte if_one_pct zeigt den hypothetischen Einzelgewinn bei 1 % der jeweiligen Kelly-Bilanz. Die festen Kontrollkonten reinvestieren separat. Ohne den besten Korb wird die verbleibende Folge neu aufgezinst. Python 3.11+, keine zusätzlichen Pakete. Im Stamm dieses PR ausführen.

```sh
git fetch origin pull/3580/head
tmp=$(mktemp -d)
git archive 2b2e134b4646c374d17f9565f6cf3f5b1f758dee research/btc81-90 research/btc101-110 | tar -x -C "$tmp"
cp -R research/qt261-280 research/qt281-300 research/qt321-340 "$tmp/research/"
cd "$tmp/research/qt321-340"
python -m unittest
python study340.py
```

[Claude #3577](https://github.com/Achi1984/meridian/actions/runs/53168585279) lieferte eine unabhängige Pfadrechnung. Optional check340.py mit [path_ref.py](https://github.com/Achi1984/meridian/blob/claude/auftrag-3577-53168585279/research/qt340-claude/path_ref.py) im PYTHONPATH. Gewichte und Kontostände stimmten bei vier historischen und 500 synthetischen Pfaden überein.
