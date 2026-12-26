# M19.01, M19.03 und M19.04 · Historisches Kontoinventar

Die jüngste Beobachtung stammt vom 23.12.2026 um 19:04 Uhr Wiener Zeit. Der Abgleich erfasst auch Kontrollvarianten und ältere Berichte. Welche Bots heute laufen, lässt sich daraus nicht ableiten.

- [Inventar und Vergleichsgruppen](quality.csv) · Alle 106 Paare aus Gruppe und Konto sind eindeutig und stimmen in beiden Quellen überein. 33 Zeilen weisen doppelte Kosten aus, 17 davon zusätzlich einen geprüften Zeitverlauf.
- [Paarbefunde](overlap.csv) · 52 Konten mit 332 messbaren Intervallen ergeben 1.326 geprüfte Paare. Davon zeigen 298 mindestens einen Treffer. Bei 179 Paaren sind Einstiege in denselben Coin und dieselbe Richtung zeitgleich. 260 Paare überlappen gleichgerichtet, 98 gegenläufig. Mehrfachzählungen zwischen Kategorien sind möglich.
- [Kontrollsummen](summary.json) · Die 14 Paare mit vollständig identischen Intervallen betreffen 19 IDs. Bei zwei davon hat der Hinweis auf fehlendes Funding Vorrang im Statusfeld. Deshalb tragen nur 17 Zeilen den Status „Identische Zeitverläufe“.

## Einordnung

Die Spalten same_side, opposite_side und identical zählen jeweils andere Konten. Leer bedeutet fehlende Messgrundlage. Die Dauer in overlap.csv ist in Millisekunden angegeben. Die paarweisen Berechnungen stammen aus MQ07. Hier werden Vollständigkeit, Eindeutigkeit und der wechselseitige Identitätsverweis gegen MQ10 geprüft. Eine Überlappung belegt weder Renditekorrelation noch unabhängige Risikobeiträge.

basic markiert den geprüften zeitlichen Verlauf mit Kostenstress. Für comparison_rank müssen außerdem alle Abschlüsse messbar sein, Positionen geschlossen und Kapital, Gebühren, Funding, Drawdown sowie Einheiten angegeben sein. Identische Verläufe entfallen. Nur bei gleicher Gruppe, gleicher Start- und Endminute, Währung, Kapital und Drawdown-Einheit werden mindestens zwei Konten nach dem hinterlegten Ergebnis bei doppelten Kosten absteigend sortiert. Gleiche Werte teilen ihren Rang. Sechs Konten ergeben drei Zweiergruppen. Die kurzen Ausschnitte mit teils nur einem Abschluss erlauben keine Handelsfreigabe. Risiko und Kostensimulation sind noch nicht vollständig vereinheitlicht.

## Reproduktion

Benötigt werden die beiden privaten Exporte und [pairs.csv aus #2601](https://github.com/Achi1984/meridian/blob/0100c12c79143ed5175ed63e6f278b2faa5f6684/scripts/mq_next/pairs.csv). SHA-256 folgt der Argumentreihenfolge mit normalisierten LF-Zeilenenden. Die undatierte Paarmatrix ist auf den geprüften Stand beschränkt. Start ab 2027 Wiener Zeit und Eingabezeitpunkte ab 2027 sind gesperrt. Python 3.12, aus diesem Ordner ausführen.

```sh
python inventory.py /lokal/Meridian_MQ10_2026-12-26.csv /lokal/Meridian_Rangliste_2319.csv /lokal/pairs.csv
python -B -m unittest -q
```
