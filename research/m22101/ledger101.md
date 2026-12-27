# M22.101–110 · Gemeinsame Einstiege

Der private Abgleich übernimmt die 25 festgehaltenen Konto- und Vorwärtsteststände aus [M22.51](../m2251/paper51.md). In 17 Konten sind 71 abgeschlossene Long-Positionen enthalten. Die übrigen acht haben keine abgeschlossene Position. Die beiden zusätzlichen Volumen- und Schattenreihen aus M22.51 gehören zu einem eigenen Versuchsaufbau und bleiben außerhalb dieses Abgleichs.

Ein gemeinsamer Einstieg hat dasselbe Instrument, dieselbe Richtung und denselben ursprünglichen Signalzeitpunkt auf Millisekundenbasis. Für die Einzelmärkte und Körbe gilt der protokollierte Einstiegstermin. Bei Maker108 zählt der Signalzeitpunkt der Order. Der tatsächliche simulierte Füllzeitpunkt kann später liegen. Teilfüllungen zählen mit ihrem ausgeführten Nominalbetrag. Verfallene Aufträge, offene Positionen und alternative Schattenausstiege zählen nicht als Abschlüsse.

| Abschlüsse je Einstieg | Zahl der Einstiege |
|---:|---:|
| 1 | 22 |
| 2 | 1 |
| 3 | 1 |
| 4 | 4 |
| 5 | 2 |
| 6 | 3 |

Die 33 unterschiedlichen Einstiege verteilen sich auf 28 Zeitpunkte. Bei zusätzlicher Unterscheidung nach Ausstiegstermin ergeben sich 53 Kombinationen. Gleiche Termine belegen keine identischen Geldbeträge oder Ausführungskurse. Verschiedene Termine belegen keine statistische Unabhängigkeit.

## Prüfung

Die Nachrechnung nutzt [paper51.py](../m2251/paper51.py) und [other51.py](../m2251/other51.py). Je Position gilt Netto = Brutto − Gebühren + Fundinggutschrift. Eine Zahlung hat ein negatives Vorzeichen. Mengen der Körbe kommen aus dem verknüpften Einstieg. Der Abgleich prüft je Konto die Zahl der Abschlüsse sowie Brutto, Gebühren, Funding und Netto. Eine Prüfsumme fixiert die sortierten, abgeleiteten Zeilen. Die Quelldateien bleiben privat. Der Abgleich bestätigt die interne Abrechnung der Simulation. Börsliche Ausführbarkeit und Vollständigkeit des externen Fundingverlaufs bleiben offen.

Mit Python 3.11 im Modulverzeichnis ausführen. SNAPSHOT bezeichnet die Verzeichnisstruktur aus M22.51 einschließlich der 25 Versionsangaben. Gebraucht werden die gespeicherten Dezemberstände. 2027 ist gesperrt.

```sh
python -m unittest test_ledger101
python ledger101.py "$SNAPSHOT"
```
