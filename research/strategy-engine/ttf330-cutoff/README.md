# TTF330 – Wochenstichtage des Viererportfolios

[Vorabplan #3961](https://github.com/Achi1984/meridian/issues/3961) · [Studie #3944](https://github.com/Achi1984/meridian/tree/6d0c4cea003fab960472739abaca878771a01d57/research/ttf330) · [Guide260](https://github.com/Achi1984/meridian/blob/3b6e6f41eb6fd96b3a36dec01ee0d7f1773474ca/research/guide260/entries.csv)

**Ergebnis vom 02.01.2027** · In den geprüften Wochenmatrizen gibt es keinen Hinweis auf eine Verwendung der Bewertungswoche für die vorherige Schätzung. 63 verschiedene UTC-Montage, je 21 pro Jahr. 126 Datumszeilen stimmen für beide Kostenpfade. Die zwei Pfade und die zwei Aufrufstellen liefern keine zusätzlichen unabhängigen Wochen.

Die separate Kalenderrechnung verwendet je Start die 26 vorherigen Montagstermine im selben Kalenderjahr, NAV von Sonntag zu Sonntag, realisierte Marktwochen und RE134 mit drei oder vier Kalendertagen Abstand zur Montagsgrenze. Das Guide260-Journal reproduziert alle 141 Marktzeilen. Der Test greift die tatsächlichen Matrizen vor dem Optimierer im Vergleich und im Gewichtexport ab. Er ersetzt Optimierung, Kapitalrechnung und Schreibzugriffe. Alle 252 Matrizen stimmen mit der Datumsauswahl bis 2e−15 absolut überein. Werden ab dem Montag alle vier Reihen verändert, bleiben sie exakt gleich. Alle 240 Kontrollen mit einer nachfolgenden Bewertungswoche sehen die Störung in allen vier Spalten. Die drei letzten Wochen pro Pfad und Aufrufstelle haben keine solche Folgekontrolle.

**Grenzfälle** · 32/63 Starts haben bereits laufende Positionen einschließlich zweier WLD-Ausstiege exakt am 24.11.2025 und 06.07.2026 um 00:00 UTC. Kein Einstieg genau am Stichtag. SQL bestätigt die Grenzfälle direkt aus den Zeitstempeln. Ein synthetischer Test des originalen Wochenaggregators ordnet den Ausstieg am Montag der neuen Woche zu. Nur der Wert unmittelbar davor gehört zur Vorwoche. Das verhindert hier einen Vorgriff, lässt aber offen, ob eine neue Quote für eine zuvor eröffnete Position gelten darf. Vor einer Ausführungsbewertung sind Altbestand, Kurszeit, Verfügbarkeit und Reihenfolge der Buchungen separat zu belegen.

Bekannte Entwicklungsdaten. Prüfung ab den archivierten Reihen, keine Validierung der vorgelagerten Signale, tatsächlicher Publikationszeiten, ETF-Handelbarkeit oder Optimierung. Unveränderte Kostenpfade gemäß #3961. Keine neue Rendite- oder Drawdownrechnung. Eine Diagnose, null neue Handelsvarianten. Ein technischer Fehlversuch im ersten Prüfkalender ließ Vorjahreswochen zu und brach beim Datumsvergleich ab. Jahresneustart gemäß #3939 korrigiert und mit test_reset abgesichert.

## Offline wiederholen

Python 3.12.16, NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0. Beide oben verlinkten Git-Objekte müssen im lokalen Klon vorliegen. Im Verzeichnis dieser Studie ausführen. Die acht Quelldateien bleiben im temporären Verzeichnis.

```sh
set -eu
tmp=$(mktemp -d)
mkdir "$tmp/input"
cp check.py test_check.py sources.sha256 result.json "$tmp/"
for f in audit.py legs330.py portfolio.py market330.csv re134.csv nav.csv weights.csv
do
  git show "6d0c4cea003fab960472739abaca878771a01d57:research/ttf330/$f" > "$tmp/input/$f"
done
git show 3b6e6f41eb6fd96b3a36dec01ee0d7f1773474ca:research/guide260/entries.csv > "$tmp/input/entries.csv"
cd "$tmp"
python -m unittest -v
python check.py > repeat.json
cmp result.json repeat.json
```
