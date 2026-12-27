# M22.151–200 · Lassen sich schlechte Einstiege vorab erkennen?

**Keine der fünf vorab festgelegten Änderungen liefert einen belastbaren Vorteil.** Die Erschöpfungsregel hilft der Rotation in den beiden frühen Jahren. Im jüngeren Zeitraum schließt sie dagegen mehr Gewinn als Verlust aus. Wir übernehmen keinen Filter und ändern keine Paperbots. 2027 bleibt gesperrt.

[Prüfplan #3005](https://github.com/Achi1984/meridian/issues/3005) · [438 Einzelsignale](signals.csv) · [Alle Fälle](comparison.csv) · [Merkmale](features.csv) · [Jahre](annual.csv) · [ALGO](algo151.md)

## 151–160 · Gewinner und Verlierer

Das eingefrorene Archiv aus #2934 enthält 322 Rotationssignale und separat 116 ALGO-Signale. Die Rotation umfasst ADA, DOGE, ETH, SOL und XRP, mit Ausbruch in der Bullenphase und einer eigenen Regel bei Seitwärtsbewegungen. Die Fenster reichen vom 29. Januar 2022 bis Ende 2023 und vom 29. Januar 2024 bis 30. November 2026 UTC. Die Rotationsdaten wechseln von Binance auf OKX. Bei ALGO stammen beide Fenster von OKX. Zeit und Börse lassen sich daher bei der Rotation nicht sauber voneinander trennen.

Jeder Einstieg erhält 100 USDT Nominalwert. Netto berücksichtigt sieben oder 14 Basispunkte je Seite auf den jeweiligen Umsatz und Funding nach Einstieg bis einschließlich Ausstieg. Ein Gewinn hat positives Netto, ein Verlust negatives. Der spätere Ausgang dient ausschließlich der Auswertung. Bei sieben Basispunkten je Seite ergibt sich für die Rotation folgendes Bild.

| Fenster | Gewinne | Verluste | Mittlerer Gewinn | Mittlerer Verlust | Gesamt netto |
|---|---:|---:|---:|---:|---:|
| 2022–23 | 64 | 83 | +4,30 | −3,72 | −33,87 |
| 2024–26 | 106 | 69 | +4,16 | −3,45 | +202,57 |

Alle Beträge sind Summen oder Mittel einzelner Ergebnisse in USDT. Es gibt kein gemeinsames Konto, keine Wiederanlage und keine Nachbesetzung. Dieser Test prüft die archivierten historischen Signale. Die 33 verschiedenen Dezember-Einstiege aus M22.101 dienen ausschließlich der Betriebsdiagnose und gehen hier nicht ein. Die Ergebnisse erlauben keine direkte Aussage über die Ursachen einzelner Dezemberverluste.

## 161–170 · Was hätten die Sperren verhindert?

Für einen Fehlausbruch muss das Hoch der letzten abgeschlossenen Viertelstundenkerze die 20 vorherigen Hochs übersteigen und der Schlusskurs wieder auf oder unter dem früheren Höchstwert liegen. Für Erschöpfung muss die Veränderung über 24 Stunden positiv und über die letzte Stunde null oder negativ sein. Die kombinierte Sperre greift schon bei einem Treffer. Die Zeitfenster und Schwellen bleiben unverändert.

Rotation 2024–26 bei sieben Basispunkten je Seite. Jeder gesperrte Einstieg wird bis zum ursprünglichen Ausstieg nachgerechnet.

| Sperre | Ausgelassen | Verluste vermieden | Gewinne verpasst | Verlust erspart | Gewinn entgangen | Differenz |
|---|---:|---:|---:|---:|---:|---:|
| Fehlausbruch | 14 | 5 | 9 | 18,01 | 70,86 | −52,85 |
| Erschöpfung | 31 | 12 | 19 | 21,39 | 122,36 | −100,98 |
| Mindestens eines | 43 | 17 | 26 | 39,40 | 150,76 | −111,37 |

Im früheren Fenster spart die Erschöpfungsregel 94,76 USDT bei 24 Verlierern und verpasst 23,35 USDT bei acht Gewinnern. Ihr verbleibendes Netto von +37,54 USDT fällt nach Abzug der fünf besten positiven Ausstiegswochen auf −61,04 USDT. Die Differenz gegenüber der Ausgangsregel dreht bei doppelten Kosten von +75,84 USDT im früheren auf −96,56 USDT im jüngeren Fenster.

Die Erschöpfungssperre kostet allein 2024 rund 90,95 USDT. Ein im Nachhinein gewählter Start 2026 hätte dagegen die kombinierte Sperre um 4,31 USDT besser aussehen lassen. Die Entscheidung verwendet beide vollständigen Zeiträume.

## 171–180 · Marktbreite, relative Stärke und Volumen

Marktbreite ist der Anteil der fünf Märkte mit positiver 24-Stunden-Rendite. Relative Stärke ist die Differenz der eigenen Rendite zum Median dieser fünf Werte in Prozentpunkten. Das Volumen der letzten Kerze wird durch den Median der vorigen 96 Kerzen desselben Instruments geteilt. Die Tabelle zeigt Mediane der Rotationssignale bei einfachen Kosten.

| Fenster und Ergebnis | Marktbreite | Relative Stärke | Volumenfaktor | Letzte Stunde |
|---|---:|---:|---:|---:|
| Früh, Gewinn | 20 % | +0,08 | 1,69 | +0,12 % |
| Früh, Verlust | 40 % | 0,00 | 1,72 | −0,09 % |
| Spät, Gewinn | 40 % | 0,00 | 1,20 | +0,09 % |
| Spät, Verlust | 40 % | 0,00 | 1,14 | +0,17 % |

Die Mediane liefern keine stabile Trennung. Die letzte Stunde zeigt in den beiden Fenstern sogar eine andere Reihenfolge. Es wurde kein zusätzlicher Schwellenwert gesucht. Die Breite bezieht sich nur auf das feste Universum. In der getrennten ALGO-Reihe gewannen im jüngeren Fenster mit und ohne Fehlausbruch jeweils 21 von 39 Signalen. Ein früher ALGO-Wert für Erschöpfung bleibt wegen fehlenden Volumens unbekannt. Ein unbekanntes Merkmal löst selbst keine Sperre aus.

## 181–190 · Verzögerung und Richtungswechsel

Die Rotation kauft um 00:15 UTC und verkauft nach 24 Stunden. Die Gegenprobe steigt 15 Minuten später zum dann verfügbaren Open ein und behält den Verkaufstermin. Der rechnerische Short beginnt zum ursprünglichen Termin und dreht Preisbewegung und Funding um. Gebühren bleiben Kosten. ALGO hat eigene archivierte Minutenpfade. Die letzte Rotationskerze endet direkt am angenommenen Einstiegszeitpunkt. Das Modell unterstellt sofortige Verarbeitung. Der verzögerte Kauf prüft diese Annahme mit kürzerer Haltedauer. Es gibt keine Garantie für Ausführung, Liquidität oder Latenz.

| Rotation | Ausgangsregel | 15 Minuten später | Short |
|---|---:|---:|---:|
| 2022–23, 7 bp | −33,87 | −33,57 | −7,24 |
| 2022–23, 14 bp | −54,42 | −54,12 | −27,79 |
| 2024–26, 7 bp | +202,57 | +184,34 | −251,89 |
| 2024–26, 14 bp | +177,91 | +159,69 | −276,56 |

## 191–200 · Gegenprüfung

Die wöchentliche Differenz wird nach UTC-Ausstiegswoche einschließlich Nullwochen gebildet. Je Familie, Zeitraum und Kostenstufe vergleichen wir fünf vorab definierte Änderungen gegen dieselbe Basis. 10.000 gepaarte Ziehungen zyklischer Vierwochenblöcke, Startwert 22151. Die Bonferroni-Korrektur für diese fünf Vergleiche ergibt zweiseitige 99-%-Intervalle. Sie korrigiert nicht die gesamte vorausgegangene Meridian-Forschung. Keine der 40 Gegenproben hat eine strikt positive Untergrenze. Zusätzlich verlangen wir positives Netto ohne die fünf besten positiven Abschlüsse und getrennt ohne die fünf besten positiven Wochen, jeweils ohne Neugewichtung. Vorherige Freigabekriterien bleiben bestehen.

In signals.csv kennzeichnen failed und tired den Fehlausbruch bzw. die Erschöpfung. 1 bedeutet Treffer, 0 kein Treffer. Die Suffixe 7 und 14 stehen für Basispunkte je Seite. In comparison.csv sind low und high Grenzen des mittleren wöchentlichen Unterschieds in USDT. Die Jahresübersicht ordnet jedem Einstieg sein Kalenderjahr zu. Alle Daten sind bekannte Entwicklungsdaten. Ein unabhängiger Vorwärtstest steht aus.

## Reproduktion

Python 3.11 mit NumPy und pandas. OLD bezeichnet die archivierten M19-Module, DATA die historischen Marktdaten und INPUT die unveränderte input.json aus #2934. Absolute Pfade exportieren. Im Modulordner ausführen.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```

[Claude #3006](https://github.com/Achi1984/meridian/actions/runs/52122123938) liefert die Referenz für die verfügbaren Merkmale aller 438 Signale. [Copilot #3008](https://github.com/Achi1984/meridian/pull/3008) prüft 2.628 Abrechnungen einschließlich beider Kostenstufen. Die vier Rotationskontrollen werden zusätzlich mit M20.186 abgeglichen.
