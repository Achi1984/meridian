# QT401–420 · Bringt der passive Einstieg einen Vorteil?

[Vorabregeln #3620](https://github.com/Achi1984/meridian/issues/3620) · [Konten](accounts.csv) · [Zerlegung](breakdown.csv) · [Identische Startzeiten](paired.csv) · [Hauptlauf](tape240.csv)

**Entscheidung** · Kein Einsatz. Das Limit verbessert die modellierten Endwerte im Hauptlauf. Trotzdem bleibt der Saldo negativ. Der positive Zwölfstundenwert beruht auf 13 modellierten Ausführungen an elf Monatsersten. Ohne besten Trade oder bei doppelten Kosten kippt er. Keine nachträgliche Wahl des Horizonts.

## QT401–405 · Gleiche Handelsgelegenheiten

Kalender aus [BTC141–150](https://github.com/Achi1984/meridian/pull/3629). Kauf 2 bp unter der Eröffnung von Minute 20 auf 0,10 USDT abgerundet. Verkauf spiegelbildlich aufgerundet. Innerhalb der ersten fünf Minuten muss der Kurs strikt über das Limit hinaus handeln. Dann gilt der volle Limitpreis, sonst null Ergebnis, keine Nachholung. Der nächste Termin bleibt in beiden Varianten gleich. Ausstieg immer als Taker am festen Ende. Annahmen je Seite 2 bp Maker und 11 bp Taker einschließlich Ausführungskosten. Stresstest 4 und 22 bp. Keine verifizierten Kontogebühren. Der Vergleich unterstellt sofortige Platzierung, ausreichende Tiefe und vollständige Ausführung. Warteschlange, Teilausführungen, Latenz und Post-only-Ablehnung sind mit Fünfminutenkerzen nicht messbar. Die gesamte erste Kerze zählt konservativ zum Markpreis-Stress.

## QT406–410 · Jan–Nov 2026

1.000 USDT, 1 % Margin insgesamt, dreifaches Nominal. Getrennte Konten. Mehrere Signale pro Tag sind abhängig. Die Zeitreihe umfasst ausschließlich Monatserste mit Folgepreisen. Die 16 Szenarien sind keine unabhängigen Versuche.

| Dauer | Limit erreicht | Taker | Maker-Einstieg | Maker Stress | Maker ohne besten |
|---|---:|---:|---:|---:|---:|
| 35 Minuten | 109/147 | 992,67 | 997,22 | 992,99 | 996,89 |
| 2 Stunden | 50/72 | 997,88 | 999,36 | 997,41 | 998,87 |
| 4 Stunden | 31/48 | 997,13 | 999,23 | 998,02 | 998,65 |
| 12 Stunden | 13/22 | 999,92 | 1.000,37 | 999,86 | 999,74 |

## QT411–415 · Was erklärt den Unterschied?

Beim Vierstundenlauf bringt die nachträgliche Beschränkung auf die 31 ausgeführten Termine den Taker-Endwert auf 998,21. Der Limitpreis bei gleicher Gebühr ergibt 998,39 und die niedrigere Einstiegsgebühr 999,23. Diese Zerlegung erklärt den Effekt, die Teilmenge war zum Einstieg unbekannt. Acht ausgelassene Taker-Gewinner entsprachen 1,27 USDT, neun vermiedene Verluste 2,35 USDT, jeweils bei konstant 10 USDT Margin ohne Wiederanlage. Der zusätzliche Vergleich auf denselben 22 Startzeiten zeigt für 2 und 4 Stunden fast identische Maker-Endwerte von 999,43 USDT.

## QT416–420 · Portfolio und Gegenprobe

Je Konto höchstens eine BTC-Position. Kelly nutzt ausschließlich vorherige abgeschlossene hypothetische Ausführungen ab 2025, ohne verpasste Limitorders als Nullrenditen zu lernen. Vor 30 Fällen oder bei nichtpositivem Mittel kein Einsatz. Danach logarithmisch optimaler Anteil aus QT261, geviertelt, multipliziert mit n/(n+30) und auf 1 % des Kontos begrenzt. Alle 16 Kelly-Konten bleiben bei 1.000 USDT. filled beschreibt den Ausführungsversuch der festen Vergleichsgröße. Das Kelly-Gewicht w steht separat im Protokoll.

[Claude #3621](https://github.com/Achi1984/meridian/actions/runs/53179200501) lieferte maker_ref.py. Übereinstimmung bei allen 924 Horizontfällen. Zum Wiederholen im Stamm dieses PR mit Git, tar, Python 3.11+, pandas und NumPy. Letzter Befehl optional mit maker_ref.py im PYTHONPATH. Keine neuen Netzwerkdaten für die Konten erforderlich.

```sh
set -e
git fetch origin pull/3629/head
tmp=$(mktemp -d)
git archive ebf843d9d6b7c19f204a4be3436cf053e060427c research/btc141-150 research/btc131-140 research/btc111-120 research/btc91-100 research/btc81-90 research/btc71-80 research/btc02-10 research/btc-lead research/btc101-110 | tar -x -C "$tmp"
cp -R research/qt261-280 research/qt401-420 "$tmp/research/"
cd "$tmp/research/qt401-420"
python maker420.py
python paired420.py
python -m unittest
python -c 'from maker_ref import fill; from maker420 import run; run(fill)'
```
