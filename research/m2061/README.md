# M20.61–80 · Konzentration und Kapitalaufteilung

[Vorabplan #2935](https://github.com/Achi1984/meridian/issues/2935) auf [#2934](https://github.com/Achi1984/meridian/pull/2934). Isolierte Offline-Simulation. Keine Aktivierung. Datenende 30.11.2026 UTC. 2027 gesperrt.

**Entscheidung** Keine Variante erfüllt das vorab festgelegte Ziel in beiden Zeiträumen bei beiden Kostenstufen. Erforderlich sind unter 15 % maximaler Rückgang und positives Netto sowohl insgesamt als auch ohne die fünf besten positiven ISO-Verkaufswochen. Kein Parameter wurde anhand der Ergebnisse angepasst. Die vorhandenen Fenster sind Entwicklungsdaten.

## M20.61–70 · Gemeinsame Begrenzung oder ALGO aus Rotation entfernen

Start je 500 USDT für das eigenständige ALGO-Konto und die Rotation. Alle Modelle verwenden dieselben Signale aus M19. Verkäufe vor Käufen. Jeder Teil behält seinen eigenen Gewinn und Verlust. Jede neue Berechnung verwendet höchstens das ursprüngliche Teilkapital und zieht offene Reserven ab. Die Positionsgröße wird bei Einstieg bestimmt. Das Limit bezieht sich auf Einstiegsnominale, nicht auf den schwankenden Marktwert.

| Modell | Regel |
|---|---|
| fixed | Unveränderte Referenz. Rotation reserviert je 50 % für ALGO und andere Longs. |
| limit | Zusammen höchstens 500 USDT ALGO. Ganze Zehnerlose proportional zu den angeforderten Losen. Rest nach größtem Bruchteil, Gleichstand zugunsten des eigenständigen Kontos. |
| cash | ALGO nur im eigenständigen Konto. Andere Longs bis zur Hälfte des Rotationskontos. Rest unverzinst. |
| full | ALGO nur im eigenständigen Konto. Andere Longs dürfen das gesamte Rotationskonto nutzen. |
| corr | Wie limit, zusätzlich gemeinsames Risikobudget bei hoher Korrelation. |

**Ergebnis bei 14 Basispunkten je Seite** in USDT. Frühes Fenster 29.01.2022 bis 31.12.2023, spätes Fenster 29.01.2024 bis 30.11.2026. Netto einschließlich Funding und modellierter Kosten. DD enthält offene Positionen auf dem 15-Minuten-Raster.

| Modell | Früh netto | DD | Ohne Top 5 | Spät netto | DD | Ohne Top 5 |
|---|---:|---:|---:|---:|---:|---:|
| fixed | −84,04 | 22,40 % | −336,47 | +975,10 | 11,11 % | +369,41 |
| limit | −102,96 | 21,06 % | −300,51 | +800,67 | 10,04 % | +329,61 |
| cash | −100,34 | 20,34 % | −293,36 | +797,55 | 10,06 % | +328,77 |
| full | −240,37 | 30,98 % | −460,12 | +1.241,37 | 16,27 % | +500,89 |
| corr | −92,59 | 19,32 % | −287,94 | +797,86 | 10,04 % | +328,86 |

Die 34 frühen und 74 späten ALGO-Einstiege kommen in beiden Referenzkonten vor. Bei limit werden alle 108 Anfragen je Kostenstufe gekürzt. Im späten Stressfall sinkt das höchste ALGO-Einstiegsnominal von 748,85 auf 499,97 USDT. Dadurch gehen 174,43 USDT Nettoertrag verloren. Die Kürzung allein beseitigt die Verluste der Rotation nicht.

Isoliert erzielt die Rotation bei 14 bp früh −134,06 USDT mit ALGO, −150,35 ohne ALGO mit Reserve und −290,39 ohne ALGO mit voller Quote. Das eigenständige ALGO-Konto im Fall cash liefert gleichzeitig +50,01 USDT. Im späten Fenster lauten die Rotationswerte +621,59, +444,04 und +887,86 USDT. Diese Attribution nutzt direkt die Teilkonten mit 500 USDT. Die Wochenstresstests der Teile lassen sich nicht addieren, da die besten Wochen unterschiedlich sind.

- [Gesamtkonten](comparison.csv) und [Teilkontoergebnisse](sleeves.csv) für 7 und 14 bp. Die Spalte passed bewertet nur die jeweilige Zeile.
- [Unabhängige Dezimalprüfung](check61.md) für 3.944 Verkaufsbuchungen. Die Referenzen [Claude #2936](https://github.com/Achi1984/meridian/actions/runs/52088557794) und [Copilot #2938](https://github.com/Achi1984/meridian/pull/2938) bestätigen 864 Loszuteilungen inklusive Einzelanforderungen und alle 20 ALGO-Spitzenwerte. Teilverkäufe sowie Kosten- und Modellvarianten sind keine unabhängigen Trades.
- Ein fehlender 15-Minuten-Kurs im frühen Fenster pro Gesamtszenario. Zwischenzeitliche Extremwerte können fehlen. Funding mit den Kursen am Abrechnungstermin, Ausführungskosten pauschal inklusive Slippage. Keine zeitgleichen historischen Orderbücher oder realen Fills. Details zur Bewertung in [M20.51–55](../m20next/risk51.md).

## M20.71–75 · Gemeinsames Risikobudget

Bei einer neuen Position neben einem bereits offenen anderen Coin werden die bisher gebundenen Einstiegsnominale vom 500-USDT-Budget abgezogen, falls die vorherige [63-Tage-Korrelation](corr.md) mindestens 0,8 beträgt oder unbekannt ist. Kein Zwangsverkauf. Bei identischem Zeitpunkt wird ALGO zuerst behandelt. Der verfügbare Rest begrenzt nur die neue Position.

Je Kostenstufe greift die Grenze bei 3 von 7 frühen und 4 von 14 späten Überschneidungen. Keine fehlende Schätzung. Das ist eine kleine Fallzahl. Im frühen Fenster erreicht auch diese Variante nur 17,01 % DD bei 7 bp und 19,32 % bei 14 bp. [Eingriffe](coverage.csv)

## M20.76–80 · Kernportfolio

[Kalender, Krypto-Kontrollen und Prüfbedingungen](core76.md). Die Tageswerte beider Krypto-Teile liegen vor. Der 60/20/20-Vergleich bleibt wegen fehlender zeitgleicher Bewertungen von RE134 und USDT je USD offen. Kein Fortschreiben von Schlusskursen oder konstanter Wechselkurs. Die [monatliche Krypto-Kontrolle](core76.csv) verwendet zusätzliche Transferkosten und liefert keine durchgängige Verbesserung.

## Reproduktion

Python 3.11. Aus research/m2061 mit den unveränderten Modulen aus den vorigen Entwürfen. OLD verweist auf M19 mit historical185.py, DATA auf die historischen Caches. INPUT und BASELINE sind input.json und m20fixed.csv aus der [Reproduktion von #2934](../m20next/README.md). Die historischen Roharchive sind nicht Bestandteil dieses Entwurfs. Die Modultests sind ohne Cache ausführbar.

```sh
set -eo pipefail
export PYTHONPATH=../m20:../m20next:$OLD
sha256sum -c SHA256SUMS
python -m unittest discover
OUT=$(mktemp -d)
python engine.py "$INPUT" "$OUT" "$DATA"
python results.py "$DATA" "$OUT"
python core76.py "$OUT/cash_marks.csv" > "$OUT/core76.csv"
python check61.py "$INPUT" "$BASELINE" "$OUT"
python verify.py "$INPUT" "$DATA" "$OUT"
for name in comparison sleeves coverage core76; do diff -u "$name.csv" "$OUT/$name.csv"; done
```
