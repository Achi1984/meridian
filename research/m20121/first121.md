# M20.121–125 · Was nach dem ersten Prozent geschah

[Vorabplan #2950](https://github.com/Achi1984/meridian/issues/2950). Die 322 ursprünglichen Long-Einstiege der Rotation ohne ALGO werden bei 7 bzw. 14 Basispunkten je Seite separat bewertet. Die beiden Kostenstufen sind keine zusätzlichen unabhängigen Einstiege. Die [Ergebnistabelle](first121.csv) verwendet das Einstiegsjahr und dieselben Entwicklungsfenster wie #2949. 2027 ist gesperrt.

## Vorab definierte Messung

- **121** · Prüfsummenabgleich der Referenz fixed.csv aus #2939. 147 frühe und 175 späte Longs. Eine Position je Coin und Einstieg, alle 644 Nettoabrechnungen auf 0,000001 USDT genau geprüft.
- **122** · Nettoaustrittswert je Einheit Einstiegsnominal am jeweiligen 15-Minuten-Eröffnungskurs einschließlich modellierter beidseitiger Kosten und Funding bis zur Beobachtung. Die Abrechnung exakt zum Einstieg ist ausgenommen. Die erste Beobachtung nach dem Einstieg und vor dem regulären Verkauf mit mindestens 1 % aktiviert den Test. Alle Kursraster dieser Longs sind vollständig. Bewegungen zwischen den Rasterpunkten bleiben unbeobachtet.
- **123** · Eine Fortsetzung liegt vor, wenn der reguläre Nettoendwert den tatsächlichen Wert beim ersten Erreichen der Schwelle übersteigt. Der erste Wert kann deutlich höher als 1 % liegen. Gleichstand zählt als Nichtfortsetzung.
- **124** · Gesondert zählen wir jede Position, die nach Aktivierung mindestens einmal auf höchstens 0,5 % fällt. Die Endmarke zählt mit. Dieser Fall muss deshalb keine vorgezogene Ausführung ermöglichen.
- **125** · Von diesen Positionen zählen wir getrennt, wie viele am Ende überhaupt positiv schließen und wie viele über den Wert bei Aktivierung zurückkehren. Die spätere Entwicklung dient nur der Auswertung. Sie fließt nicht als Merkmal in eine Entscheidung ein.

## Beobachtungen bei 14 Basispunkten je Seite

| Ereignis | 29.01.2022–31.12.2023 | 29.01.2024–30.11.2026 | Gesamt |
|---|---:|---:|---:|
| Long-Einstiege | 147 | 175 | 322 |
| Erreichen vor dem Verkauf mindestens +1 % | 87 | 126 | 213 |
| Davon Schluss über dem ersten Wert | 37 | 67 | 104 |
| Davon Schluss im Minus | 33 | 29 | 62 |
| Rückgang auf höchstens +0,5 % nach Aktivierung | 66 | 91 | 157 |
| Nach Rückgang zum Schluss im Plus | 33 | 62 | 95 |
| Nach Rückgang zum Schluss über dem ersten Wert | 23 | 39 | 62 |

Im jüngeren Fenster schlossen 39 von 91 Positionen nach einem Rückgang sogar über dem Wert bei Aktivierung. Eine automatische Glattstellung aller Rückläufe könnte deshalb profitable Erholungen abschneiden. Bei 7 Basispunkten erreichten 230 von 322 Positionen die Schwelle. Von den 168 Rückläufen endeten 61 oberhalb des ersten Werts. Diese Häufigkeiten quantifizieren noch nicht die Gewinnwirkung einer Ausstiegsregel.

## Reproduktion

Im Modulordner mit Python 3.11. OLD enthält die ursprünglichen M19-Module, DATA die historischen Preis- und Fundingarchive nach #2934, FIXED die Referenz aus #2939. OUT ist ein vorhandenes temporäres Verzeichnis. Die ebenfalls erzeugte first_detail.csv dient dem Abgleich einzelner Entscheidungen.

```sh
export PYTHONPATH=../m20next:$OLD
python -m unittest test_first121
python first121.py "$DATA" "$FIXED" "$OUT"
diff -u first121.csv "$OUT/first121.csv"
```
