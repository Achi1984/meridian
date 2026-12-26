# M19.73 · Übertragung auf liquide Vergleichsmärkte

**Keine Bestätigung einer breiten Übertragbarkeit.** Unter den 30 ausgewählten Märkten lieferten 28 die benötigten Daten. Bei 7 Basispunkten je Seite blieben 13 der 28 OI-Konten positiv, bei 14 Basispunkten 11. Ohne die drei größten positiven Abschlüsse pro Konto blieb keines im Plus. Die kurze Historie und die geringe Zahl von Verlängerungen begrenzen die Aussagekraft. Bei Konten mit höchstens drei Gewinnen ist dieser Stresstest mechanisch nicht positiv.

| Vergleich | Märkte | Trades | Verlängert | Mittleres Netto 7 bp | Mittleres Netto 14 bp |
|---|---:|---:|---:|---:|---:|
| Originalauswahl, fest vier Stunden | 28 | 153 | 0 | −15,78 | −23,03 |
| Originalauswahl, M19.64 | 28 | 152 | 18 | −18,76 | −25,97 |
| Mit Ersatzmärkten, fest vier Stunden | 30 | 157 | 0 | −14,02 | −20,98 |
| Mit Ersatzmärkten, M19.64 | 30 | 156 | 19 | −16,64 | −23,56 |

[Auswahl](coverage.csv) · [Konten](results.csv) · [Mittelwerte in USDT](summary.csv). Eigene Konten zu 1.000 USDT, arithmetisches Mittel einschließlich XRP ohne Trade. Kein gemeinsames Portfolio.

## Stichprobe

Das verfügbare [M19-Universum](../../m19/README.md) ohne BTC und ALGO, einschließlich ETH, dient als Ausgangspunkt. Auswahl nach Binance-USDT-Perpetual-Umsatz in USDT am 22.10.2026 UTC. Nur Märkte mit 96 vollständigen Viertelstunden beim Ranking. Das ist eine begrenzte Auswahl aus dem archivierten Bestand. Die Auswahl der Ursprungsliste kann selbst rückblickend verzerrt sein. Die Bewertung beginnt nach 100 Viertelstunden Vorlauf am 23.10. und endet am 20.12.2026 UTC. Die letzten acht Stunden bleiben für Ausstiege reserviert.

Für LIT und VVV fehlten Binance-Spotarchive. Diese Märkte zählen weder als null noch als Verlust. Die Zusatzrechnung ersetzt sie durch ASTER und TRX auf Rang 31 und 32. Die ursprüngliche Auswertung bleibt separat. Für PEPE gilt der Binance-Futures-Kontrakt 1000PEPE. Die Käuferanteile sind dimensionslos.

## Methode und Grenzen

OKX-Signal wie M19.29, Binance-Aggressorkaufanteil in der abgeschlossenen Viertelstunde bei Futures über und bei Spot höchstens 50 Prozent. OKX-Einstieg nach fünf Minuten aus der Minutenhistorie. Ausstieg nach vier Stunden ab Signal, bei positivem Kurs gegenüber Kauf und gegenüber dem Schluss 30 Minuten zuvor sowie steigendem OI nach acht Stunden. Binance-OI jeweils fünf Minuten vor Signal und Entscheidung. Einzelne Konten mit einem Platz und Einsatz maximal 1.000 USDT oder verfügbarem Guthaben. Funding nach Einstieg bis einschließlich Ausstieg. Blockierte Signale werden übersprungen. Die Ausstiege basieren hier auf OKX-Viertelstundenopens ohne Prüfung der ersten Handelsminute. Eine Ausführung zu diesen Kursen ist eine Annahme. Der Zeitraum überschneidet sich mit der ALGO-Untersuchung.

## Reproduktion

Die Eingaben /tmp/m19.zip und /tmp/bvol stammen aus M19.01. Weitere öffentliche OKX-Minuten und Binance-Vision-Archive landen unter /tmp/m198peer. Die Prüfsumme über die benutzten Zusatzdateien dient dem Wiederholungsvergleich. Sie ersetzt keine unabhängige Bestätigung der Datenquellen. Vor 2027 in Wien aus diesem Verzeichnis ausführen.

```sh
python -B acquire.py
python -B compare.py /tmp/m198out
python -B -m unittest -q
for f in coverage.csv results.csv summary.csv sources.sha256; do cmp "$f" "/tmp/m198out/$f" || exit 1; done
```
