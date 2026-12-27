# M20.41–60 · Kapitalsteuerung beim Einstieg

[Vorabplan #2930](https://github.com/Achi1984/meridian/issues/2930) auf [#2929](https://github.com/Achi1984/meridian/pull/2929). Kein Parametervergleich nach Sichtung der Ergebnisse, keine Aktivierung. Datenende 30.11.2026 UTC. Beide Zeitfenster sind Entwicklung, 2027 bleibt gesperrt.

**Entscheidung** Die BTC-Regel reduziert den maximalen Rückgang in drei von vier Vergleichen, senkt aber in jedem Fall den Nettoertrag. Die feste Aufteilung bleibt Vergleichsmaßstab. Beide Teilkonten halten gleichzeitig ALGO, zeitweise fast 75 % des Anfangskapitals. Die Aufteilung auf zwei Strategien allein begrenzt diese Konzentration nicht.

## 41–45 · Historische Zuordnung

1.967 BTCUSDT-Tagesschlusskurse vom 13.07.2021 bis 30.11.2026. Ab November 2021 jeweils die letzte vollständige 15-Minuten-Kerze der monatlichen Binance-Spot-Archive mit SHA256-Kontrolle. Davor 111 Schlüsse aus dem in [#2768](https://github.com/Achi1984/meridian/pull/2768) fixierten 4-Stunden-Archiv. Alle 30 November-Schlüsse stimmen überein. Das Kursfenster endet am Vortag. Der volle Tagesschluss ist erst an der UTC-Tagesgrenze verfügbar.

M19-Journale aus controls205 und study195 mit ursprünglicher Auswahl, Lotgrößen und Teilverkäufen rekonstruiert. Alle 1.100 Buchungen der beiden halben Konten bei beiden Kostensätzen passen nach Zeit und gerundetem Ergebnis zu [#2783](https://github.com/Achi1984/meridian/pull/2783). [Phasen](phases.csv) nach Einstieg und Ausstieg getrennt, Ergebnis jeder Buchung genau einmal je Sicht. Keine Aussage über die Ursache. Die BTC-Seitwärtsphase liefert im frühen 14-bp-Fall nur eine Buchung. Sie ist nicht gleich der alten internen Seitwärtsstrategie.

## 46–50 · Feste Regel

Zwei getrennte Teilkonten mit 500 USDT. Das erste hält ALGO, das zweite die Rotation mit jeweils halbem Budget für ALGO und den anderen Long. Am Beginn jedes Testfensters 100 %, erster Schritt vor dem ersten Einstieg. BTC über 102 % des 200-Tage-Mittels führt Richtung 100 %, unter 98 % Richtung 25 %, sonst Richtung 50 %. Pro Tag maximal 25 Prozentpunkte. Nur neue Positionen werden skaliert. Vorhandene Positionen werden nicht umgeschichtet. Freie Mittel bleiben unverzinst.

| Zeitraum | bp je Seite | Netto fest | Netto dynamisch | Ohne 5 beste Wochen fest | Ohne 5 beste Wochen dynamisch |
|---|---:|---:|---:|---:|---:|
| 29.01.22–31.12.23 | 7 | −8,25 | −60,32 | −282,50 | −192,23 |
| 29.01.22–31.12.23 | 14 | −84,04 | −101,67 | −336,47 | −224,77 |
| 29.01.24–30.11.26 | 7 | +1.115,72 | +978,34 | +490,36 | +353,82 |
| 29.01.24–30.11.26 | 14 | +975,10 | +878,29 | +369,41 | +273,23 |

USDT nach Modellkosten und Funding. Je Modell fünf beste positive ISO-Verkaufswochen separat abgezogen, keine erneute Positionsberechnung. [Claude](https://github.com/Achi1984/meridian/actions/runs/52086023364) bestätigt per Referenzfunktion 1.739 Tagesgewichte. [Copilot #2933](https://github.com/Achi1984/meridian/pull/2933) liefert die Gegenrechnung aller acht Wochenstresswerte. Beide Funktionen sind hier unter eigenem Namen eingefroren.

## 51–60 · Grenzen

- [Offene Positionen und Kosten](risk51.md) mit simulierten 15-Minuten-Bewertungen. Keine gemessenen Ausführungskosten.
- [RE134 und gemeinsames Konto](core56.md) mit separater USD-Rechnung. 60/20/20 bleibt mangels synchroner Wechselkurse und RE134-Bewertungen gesperrt. Kein unterstellter Gleichkurs.

## Reproduktion

Python 3.11. Im Verzeichnis research/m20next. OLD enthält die ursprünglichen M19-Module mit controls205.py. DATA verweist auf den vorhandenen lokalen historischen Cache inklusive btc200, m193 und m19205. FLOWS enthält die vier in #2929 fixierten CSVs. Die Roharchive sind nicht Teil dieses PR. Ohne Cache sind die Modultests und der Tabellenabgleich verfügbar.

```sh
set -eo pipefail
export PYTHONPATH=../m20
sha256sum -c SHA256SUMS
python -m unittest discover
tmp=$(mktemp -d)
PYTHONPATH="$OLD" python extract.py "$DATA" "$tmp/input.json" > "$tmp/m20journal.csv"
python prices.py "$DATA" > "$tmp/btc.csv"
python report.py "$tmp/input.json" "$tmp/btc.csv" "$FLOWS" "$tmp"
diff results.csv "$tmp/results.csv"
diff phases.csv "$tmp/phases.csv"
PYTHONPATH="$OLD" python risk51.py "$DATA" "$tmp/m20fixed.csv" "$tmp/marks.csv" | diff -u risk51.csv -
PYTHONPATH="$OLD" python risk51.py "$DATA" "$tmp/m20dyn.csv" "$tmp/dynmarks.csv" | diff -u risk51dyn.csv -
```
