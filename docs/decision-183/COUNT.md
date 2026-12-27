# Teilzählung aus acht Tabellen

Unter der projektweiten Zählregel einschließlich Auswahlvergleichen sind **mindestens 136 dokumentierte Prüfkonfigurationen** in acht Belegtabellen einzeln nachvollziehbar. Für die erweiterte Zählung siehe definitions.csv. Die Werte verwenden unterschiedliche Einheiten und Bezugsperioden. Daraus folgt keine Erfolgsquote. Die Vollzahl K und eine belastbare Obergrenze bleiben offen. 136 darf nicht als Nenner für die Freigabe eingesetzt werden.

| Reihe | Zahl | Zählung und Doppelungen |
|---|---:|---|
| [M13](https://github.com/Achi1984/meridian/blob/a4514795556c46d5a099ffcf7d42b8da20b4a4df/scripts/m13/registry/README.md) | 87 | 21 Konten, 56 Ereignisschnitte und 8 Paarvergleiche nach alter Bereinigung. Zwei zuvor als Wiederholung behandelte Definitionen paired-90-down-long und paired-90-down-short nutzen laut Dokumentation zufällig dieselbe Stichprobe. Sie zählen als eigene Regeln. 25 weitere Wiederholungen bleiben außen vor. |
| M14 | 14 | Sechs Long-Regeln nach Rücksetzern aus #2411, je ein Beleg über alle Märkte 2025. Acht Risikoregeln für junge Shorts aus #2459, alle acht verfehlten ihr Ziel. |
| M15 | 11 | Sieben Kontoregeln aus #2510 und vier weitere aus #2513. M15.70 und M15.77 bleiben bei erneuter Nennung mit gleichem Ergebnis einmalig. |
| M17 | 10 | Fünf Signalregeln je BTC und ETH aus #2531. Neun abgelehnt, eine reine Forschungsidee. |
| [M19](https://github.com/Achi1984/meridian/blob/76be224287752ed6dc916646055039dbab9f281a/scripts/m19100/study185.py) | 14 | Sieben Kontoregeln einschließlich der vier Vergleichsregeln, jede mit und ohne Größenbegrenzung. Pro Kombination nur ein Beleg aus 2024–26 bei 7 bp. M19.183 ohne Begrenzung ist Datensatz 9. Diese Tabelle nutzt ein längeres Raster als erlaubt. Nur Kennungen zählen, keine Ergebnisse verwenden. |

Die Zählung betrifft unterscheidbare ausgewertete Konfigurationen einschließlich Kontrollen, die bei der Auswahl verglichen wurden. Sie misst keine statistische Unabhängigkeit. Publizierte Berichte belegen die dokumentierten Auswertungen. Eine Neuabrechnung fand nicht statt. Der Commit bezeichnet die jeweilige Belegfassung. Weitere Versuchsreihen, abgebrochene interne Läufe und nachträgliche Auswahlvergleiche sind nicht vollständig aufgeschlüsselt. Weder die Zahl der Zuordnungen noch die Zahl der Tabellenzeilen begrenzt die intern durchsuchten Parameterkombinationen. Keine Korrektur anhand dieser Untergrenze freigeben.

## Reproduktion aus den Originaltabellen

Im Verzeichnis dieser Datei mit lokal verfügbaren Git-Objekten ausführen. Die Quelldateien liegen unter scripts. Das Skript kontrolliert acht feste SHA-256-Prüfsummen vor dem jeweiligen Import. Datenzeilen werden ab eins ohne Kopf gezählt.

```sh
set -eu
src=$(mktemp -d)
python3 - <<'PY' > "$src/paths"
from count import A, B, C, PINS
for line in PINS.strip().splitlines():
    path = line.split()[1]
    print({'m17': B, 'm19100': C}.get(path.split('/')[0], A), path)
PY
while read -r ref path; do
  mkdir -p "$src/$(dirname "$path")"
  git show "$ref:scripts/$path" > "$src/$path"
done < "$src/paths"
python3 count.py "$src" > "$src/check.csv"
diff -u count.csv "$src/check.csv"
```

## Erweiterung auf 15 Tabellen

[definitions.csv](definitions.csv) enthält 178 belegte Schlüssel. Hinzu kommen drei gesonderte Modi 193–195 aus scores195.csv, vier Fundingregeln und fünf Portfolios aus #3004 sowie 30 Kombinationen aus Modell und Platzanzahl aus #3014, #3019, #3024 und #3029. Nur dokumentierte Reihen. Die Mehrfachbelegung in M23 wird als eigener Parameter gezählt. Gleiche Modellnamen je Platzanzahl über verschiedene M23-Pakete werden vorsichtig zusammengeführt, selbst wenn sich interne Details geändert haben. M23.51–100 nur dokumentiert. Keine Wiederholung von Strategievarianten. Quellwerte der längeren M19.185-Tabelle sind in count.csv ausgespart.

Für die Ergänzung nach obigem Schritt mit erhaltenem src ausführen.

```sh
python3 - <<'PY' > "$src/more"
from extend import PINS
for key,(p,c,h) in PINS.items():
    print(c,p,key)
PY
while read -r rev path file; do
  mkdir -p "$src/$(dirname "$file")"
  git show "$rev:$path" > "$src/$file"
done < "$src/more"
python3 extend.py "$src" "$src" | diff - definitions.csv
```

Offen bleiben insbesondere V12, LS, MR, RE, GB, nicht vollständig erfasste M-Reihen und informelle Auswahlvergleiche. Für jeden Lauf fehlen teils ursprünglicher Parameterraum, Abbrüche oder Belege der Gleichheit. Ohne vollständige Versuchsprotokolle lässt sich aus einem Ergebnisexport keine Obergrenze ableiten.
