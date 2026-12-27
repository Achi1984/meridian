# M20.76–80 · Kernportfolio und Kontrollen

**76 – Zuordnung.** Die Rotation enthält im Fall cash kein ALGO. Die verbleibende Long-Strategie darf maximal die Hälfte ihres Teilkontos verwenden. Das übrige Kapital bleibt unverzinst. Das separate ALGO-Konto behält seine eigenen Signale. Bei 60 % RE134, 20 % Rotation und 20 % ALGO entfallen anfänglich höchstens 10 % des Gesamtbudgets auf die Long-Strategie der Rotation. Das ist keine Begrenzung der späteren Marktwertgewichte.

**77 – Kalender.** Beide Krypto-Teilkonten liegen je Kostenfall für alle 702 und 1.037 Tage der Fenster aus #2935 vor. Je Tag gilt die Bewertung um 00:00 UTC des Folgetags. Die Anfangsbewertung beträgt je 500 USDT. Der Import prüft die Prüfsumme, alle Kalendertage und beide Konten.

**78 – Wechselkurs und Kern.** Die archivierte RE134-Berechnung aus #2898 gibt die Werte an US-Handelstagen aus. Der Abgleich aus #2934 enthält 482 bzw. 713 Sitzungen. Es fehlen einerseits RE134-Werte zu den 703 bzw. 1.038 UTC-Grenzen einschließlich Start, andererseits gleichzeitige USDT je USD. DEXUSEU erfasst EUR/USD und CBBTCUSD den Bitcoinpreis. Im verfügbaren Cubrik-Instrumentenkatalog war kein direkter USD/USDT-Kassamarkt nachweisbar. Keine Fortschreibung, Gleichkursannahme oder Umrechnung über andere Stablecoins.

**79 – Reine Krypto-Kontrolle.** Die Gewichte starten mit 50/50 und laufen dann frei oder werden monatlich zurückgesetzt. Die zwei 500-USDT-Konten werden als anteilig skalierbare Nettozeitreihen betrachtet. Jede Umbuchung einschließlich Anfang und Ende kostet zusätzlich 7 bzw. 14 Basispunkte je Seite. Das Modell bildet keine Neuberechnung der Lotgrößen nach Umbuchung ab. Der Tages-Drawdown kann zwischenzeitliche Verluste übersehen. Für den Hauptvergleich gelten die 15-Minuten-Werte aus dem eigenständigen Handelsjournal.

| 14 bp je Seite | Netto USDT frei | Netto USDT monatlich | Tages-DD frei | Tages-DD monatlich |
|---|---:|---:|---:|---:|
| 2022–23 | −102,85 | −111,07 | 18,86 % | 22,18 % |
| 2024–Nov. 2026 | +792,52 | +811,61 | 7,73 % | 7,22 % |

**80 – Gemischtes Konto.** Die Funktion synchronized prüft, ob USD-Nettoinventarwert und Wechselkurs die exakt gleichen UTC-Grenzen für die jeweilige Kostenstufe abdecken. Bei vollständigen Daten berechnet sie 60/20/20, 50/50 Krypto und RE134 allein mit 1.000 USDT über core56.compare. Sie weist Tages-Drawdown und Stress ohne die fünf besten positiven Wochen der Bewertungsänderung aus. Dieser Stress weicht von der Betrachtung reiner Verkaufswochen im Haupttest ab. Die Mischrechnung ist nur synthetisch geprüft. Eine historische Rendite oder Freigabe lässt sich daraus nicht ableiten.

## Reproduktion

Im Verzeichnis research/m2061 mit den Modulen aus #2934 und #2929. Die Eingabedatei stammt aus risk51.py mit dem Szenario cash.csv aus engine.py.

```sh
export PYTHONPATH=../m20:../m20next
python core76.py /tmp/m2061/cash_marks.csv | diff -u core76.csv -
python -m unittest test_core76
```
