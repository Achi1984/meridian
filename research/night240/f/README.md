# M19.236–240 · Abschluss der 45 Prüfaufträge

**Keine Freigabe.** Alle [45 Nummern](coverage240.csv) aus #2778 sind einzeln belegt. Bei fehlender Messgrundlage ist der Befund eine Datenlücke. Keine Änderung an Bots, Betrieb oder Hauptzweig. M19.221 wird hier gegenüber #2783 korrigiert.

## M19.236 · Korrektur der Liquidationsabdeckung

Das Teilarchiv m194ctx enthält nur ALGO. In einem weiteren vorhandenen M18-Archiv liegen jedoch auch BTC- und ETH-Meldungen vor. Die pauschale Aussage in CASCADE225.md, es gebe an keinem Testtag solche Daten, ist damit überholt. Die [Stichprobe](sample240.csv) enthält ausschließlich Monatserste mit Ereignis- und Empfangszeit am gleichen UTC-Tag. Von 114 Dateien stimmen alle SHA-256-Werte mit dem lokalen M18-Prüfprotokoll überein. Das [Manifest](m18hashes.csv) belegt die Identität dieser Kopien, keine Signatur des Anbieters.

| Zeitraum | Gemeinsame gültige Tage | BTC-Meldungen | ETH-Meldungen | Passende Preisstürze |
|---|---:|---:|---:|---:|
| 29.01.2022–31.12.2023 | 22 von 702 | 24.088 | 16.768 | 0 von 47 |
| 29.01.2024–30.11.2026 | 33 von 1.037 | 42.511 | 40.382 | 0 von 40 |

Am 01.05.2022 hat eine BTC-Zeile Preis null, am 01.07.2024 eine ETH-Zeile. Wie in M18 entfällt jeweils das ganze Paar. Auch an diesen beiden Tagen gab es kein 3%-Signal. 123.749 Meldungen auf 55 gültigen Tagen erlauben keinen Abgleich mit den 87 Kursstürzen. Keine Fortschreibung auf andere Tage und kein Rückschluss auf nicht gemeldete Ereignisse. Eine Handelsregel allein aus der Zahl oder Höhe von Liquidationen war nicht vorab festgelegt. Die Preisproxy-Rechnung bleibt unverändert. Quelle der bestehenden Stichprobe ist Tardis, Binance Futures, Pfadmuster https://datasets.tardis.dev/v1/binance-futures/liquidations/YYYY/MM/01/SYMBOL.csv.gz .

## M19.237 · Reproduktion

- [Gegenrechnung A–C](CONTROL240.md) auf #2783, 79f79776782610a80e74b5300d5ad0e0cfb3dfdc. Die sechs Tabellen zu M19.215 wurden zusätzlich mit der ursprünglichen Rechnung und der Claude-Referenz #2779 bytegleich erzeugt. Auch die 24 Rohbücher und 123 Zeitpunkte stimmen mit dem kompakten Export überein.
- [D](../d/README.md) aus #2786, 184b39d65494f64427afae79b3059f0916c475a8. Referenz [#2784](https://github.com/Achi1984/meridian/tree/3aff244a881e6e4470019a4eb4692b1110757799/research/re2635) zu #2777. Alle 72 Konten und 1.152 Abschlüsse neu berechnet. Zweite Rechnung aus ursprünglichen Handelszeiten und Spotarchiven bestätigt zusätzlich alle 180 Risikoszenarien einschließlich Anzahl, früheren Exits, Netto, Drawdown und beiden Konzentrationswerten.
- [E](../e/README.md) aus #2788, 7e46d138b0868f09e53dd4aab1739251ca48f13e. Die unabhängige Dezimalrechnung bestätigt 288 Kennzahlen aus neun eingefrorenen Exporten über alle 48 Fälle. Die 448 Einzelentscheidungen der 112 Fenstervergleiche stimmen mit den Hürden aus M19.210 überein.
- 44 hier ausgeführte und bestandene Unittests. Davon 16 aus A–C, fünf von Claude #2779, je fünf für D und E und 13 für F. Die früheren 14 Tests aus #2784 sind darin nicht enthalten. Claude #2781 lieferte dort den Signalvergleich. Zwei separate Codex-Prüfungen lieferten test_control240.py und check235.py mit Grenztests. Die GitHub-Zuweisungen an Copilot #2780 und #2782 scheiterten laut Übergaben mit HTTP 403. Kein Copilot-Ergebnis angerechnet.

## M19.238–239 · Robustheit und Ablehnungen

Bei 14 bp je Seite ergibt sich für die spätere OKX-Rotation aus 1.000 USDT ein Netto von +1.244,43 USDT bei 12,71 % realisiertem Drawdown. Ohne fünf beste Wochen bleiben +501,65. Früh sind es −267,79 bzw. −573,60. In den 42 späteren Verlustwochen verliert die Rotation 621,30. Von sechs zusätzlichen Trendkonten bleibt der DOGE-Beitrag nach Abzug eigener Topwochen mit +123,79 positiv, aber nur fünf Wochen werden vollständig ausgeglichen. Die Konten hatten je 1.000 USDT separat. Kein Schluss auf einen gleich großen gemeinsamen Kapitaleinsatz.

Alle 16 Carry-Läufe verlieren. Der Preisproxy verliert bei 14 bp in allen vier Fällen nach Abzug der besten Wochen. Von acht Mischungen mit zwei Kapitalhälften besteht keine die 14 Hürdenfälle. EMA mit HA im Mix bei 14 bp und 15 Minuten früh −140,59 und spät +123,31, spät ohne beste Wochen −1.171,30 als rechnerischer Beitragsabzug. DCA früh +533,94 und spät −269,30. Kein Risikoausstieg löst die Schwäche beider Perioden. Die RE-Rechnung verwendet 15-Minuten-Schlusswerte für Drawdown und entfernt nur positive Beiträge. M19 verwendet realisierte Saldierung und genau fünf beste aktive Wochen bei mehr als fünf Wochen.

Kein passendes Buch für die historischen ALGO-Einstiege. Keine Nachweise für Fills, Orderlatenz, Slippage oder ausführbare Tiefe. Funding mit historischen Terminen und Perpetual-Open als Markpreisnäherung. Die fünf fehlenden Spotintervalle je Coin vom 24.03.2023 bleiben offen. Alle Gegenproben betreffen dieselbe Historie. Kein unabhängiger Zukunftstest.

## M19.240 · Übergabe

Alle Prüfblöcke sind dokumentiert. Offen bleiben Messdaten, keine ausstehenden Parameterentscheidungen. Die folgenden Befehle setzen vorhandene Archive voraus. M19_DIR verweist auf scripts/m19100, RE_REF auf die oben verlinkten CSVs aus #2784, M18_LIQ auf den Ordner mit YYYY-MM-DD-SYMBOL.csv.gz. Absolute Pfade verwenden. Aus diesem Verzeichnis mit Python 3.11+, pandas 2.2 und NumPy starten. Keine Netzabrufe.

```sh
export M19_DIR RE_REF M18_LIQ
export M19_CACHE=/tmp
PYTHONPATH="$M19_DIR" python -m unittest -q test_losses215 test_carry220 test_cascade225 test_execution230
PYTHONPATH="$M19_DIR/../../research/m19240_claude" python -m unittest -q ref240
(cd ../d && python -m unittest -q test_replay)
(cd ../e && PYTHONPATH="$M19_DIR" python -m unittest -q test_portfolio)
python -m unittest -v
python check235.py "$M19_DIR" ../e/portfolio235.csv
```
