# M19.141–145 · Warum die OI-Gewinnsicherung 2026 besser abschnitt

**Entscheidung am 26.12.2026** Die 60-Minuten-Verkäufe erklären den größten Teil der Ergebnisänderung bei Adaptive. Die bisherige Marktphase trennt gute und schlechte Ausstiege nur unzureichend. Keine der 32 Varianten besteht alle sechs vorab festgelegten Vergleiche. Keine Änderung der Paperbots.

[Prüfplan](https://github.com/Achi1984/meridian/issues/2712) · [Bestehensmatrix](gates145.csv) · [360 Kontoläufe](scores145.csv)

## M19.143 · Wohin der Gewinn ging

Vergleich des ersten OI- und Volumensignals mit dem regulären Adaptive-Verkauf bei exakt gleicher Einstiegsmenge. Positiv bedeutet Vorteil des früheren Verkaufs. Die Zeilen für 120 und 180 Minuten enthalten nur Fälle ohne vorherigen Ausstieg. Beträge in USDT bei doppelten Kosten.

| Erster Ausstieg | 2024–25 besser / Fälle | Differenz | 2026 besser / Fälle | Differenz |
|---|---:|---:|---:|---:|
| 60 Minuten | 1/10 | −305,73 | 5/5 | +38,61 |
| 120 Minuten | 4/6 | +8,70 | 3/4 | +1,14 |
| 180 Minuten | 1/5 | −26,54 | 3/5 | +14,26 |
| Gesamt | 6/21 | −323,57 | 11/14 | +54,01 |

2024–25 stieg ALGO nach den frühen Verkäufen oft weiter. Der reine Kurseffekt betrug −324,48 USDT. Gebühren und Funding brachten zusammen +0,91. Selbst ohne den größten Einzelbeitrag blieben −196,74. Ein nachgerückter Trade brachte +9,94, veränderte Positionsgrößen −0,94. Damit lag der Kontounterschied bei −314,57. 2026 kamen +54,04 aus dem Kursverlauf und rund −0,02 aus Gebühren und Funding. Der Kontovorteil betrug +54,07. Bei Recovery lag die entsprechende Kontodifferenz bei −185,68 bzw. +15,34.

2026 entfielen sieben der 14 vorzeitigen Verkäufe auf Bärenphasen, 2024–25 nur zwei von 21. Auch innerhalb der Seitwärtsphasen wechselte das Ergebnis der 60-Minuten-Verkäufe von −197,61 bei sieben Fällen auf +19,01 bei drei Fällen. Die Zusammensetzung nach Marktphase erklärt daher nur einen Teil. Die Analyse zeigt, wann der spätere Verkauf besser war. Welche Marktmechanismen dafür verantwortlich waren, bleibt offen.

[Kontodifferenzen](causes145.csv) · [Einzelbeiträge](detail145.csv) · [Claude-Referenz](https://github.com/Achi1984/meridian/issues/2713)

## M19.141 und M19.142 · Die Phase beim Einstieg

M19.127 klassifiziert die letzten 28 abgeschlossenen UTC-Tage aus BTC und ETH. Je Lauf gilt die bestehende Regel aus [M19.140](RESEARCH140.md) entweder immer oder ausschließlich in einer Phase. Andernfalls gilt der bisherige Adaptive-Ausstieg. 29.01.2024 bis einschließlich 20.12.2026, 14 Basispunkte je Seite plus Funding.

| Adaptive | Geänderte Verkäufe¹ | Netto | Ohne fünf beste Wochen | Realisierter Drawdown |
|---|---:|---:|---:|---:|
| Kontrolle | 0 | 716,19 | 60,02 | 8,49 % |
| Teilverkauf Bär | 5 | 716,97 | 52,92 | 8,49 % |
| Teilverkauf seitwärts | 14 | 677,68 | 76,15 | 8,51 % |
| Teilverkauf Bulle | 6 | 725,59 | 92,12 | 8,49 % |
| OI Bär | 9 | 720,45 | 48,52 | 8,49 % |
| OI seitwärts | 23 | 576,48 | 31,90 | 8,98 % |
| OI Bulle | 4 | 591,13 | 40,50 | 8,60 % |

¹ Im jeweils simulierten Konto einschließlich nachgerückter Positionen. Beim Teilverkauf in Bullenphasen bleiben ohne die fünf besten Wochen 2024–25 −9,08 und 2026 −40,81 USDT. Nur ein Verkauf änderte sich 2026. Die positiven Gesamtzahlen sind deshalb schwach abgesichert.

## M19.144 · Was trägt der Short bei?

[Wochen und Barreserve](mix145.csv). Je 50 % Long und M19.124 Short gegen 50 % Long plus unverzinste Reserve. Adaptive ohne zusätzliche Ausstiegsregel, doppelte Kosten.

| Zeitraum | Mit Reserve | Mit Short | Differenz |
|---|---:|---:|---:|
| 2024–25 | 313,28 | 219,14 | −94,14 |
| 2026 | 46,02 | 109,30 | +63,28 |
| Gesamt | 359,34 | 328,47 | −30,86 |

Der Short selbst verlor insgesamt 23,00 USDT. Die veränderte Long-Größe kostete weitere 7,86. Von 24 negativen Long-Wochen half der Short in sechs und glich vier ganz aus. In fünf verloren beide. Die Korrelation in 25 gemeinsam aktiven Wochen betrug −0,17. Ohne die jeweils fünf besten Wochen sank das Ergebnis von +31,04 auf +10,15 USDT. Beim Recovery-Mix kostete der Short gegenüber Reserve 32,92 USDT einschließlich Größeneffekt. Nur elf gemeinsam aktive Wochen und eine Korrelation von −0,03 belegen keine Unabhängigkeit.

## M19.145 · Vergleichsbedingungen und Reproduktion

Vier Kontotypen mit jeweils 1.000 USDT Startkapital. Ein Long-Platz für Adaptive bzw. Recovery oder je ein halber Long- und Short-Platz. Identische nominale Limits je Vergleich, keine Angleichung nach später realisierter Volatilität. Gebührenreserve, Losgröße, Minutenpreise, Reihenfolge und Funding wie M19.140. Drawdown aus realisierten Verkäufen, offene Verluste können höher liegen. Historische Simulation ohne Nachweis tatsächlicher Fills.

Je Variante müssen Gesamtzeitraum, 2024–25 und 2026 bei 7 und 14 Basispunkten je Seite bestehen. Netto positiv und mindestens 90 % der Kontrolle, Drawdown höchstens wie Kontrolle, Rest ohne eigene sowie ohne beste fünf UTC-Verkaufswochen der Kontrolle positiv, eigener Rest besser als bei der Kontrolle. Jahresläufe 2024 und 2025 ergänzend. Getrennte Kontostarts, keine Addition der Teilperioden. Die Historie wurde bereits untersucht. 2027 bleibt gesperrt.

Mit den bisherigen eingefrorenen Archiven aus scripts/m19100 ausführen. Für den optionalen letzten Schritt ref145.py aus #2713 auf PYTHONPATH legen. 256 wiederholte Einzelabrechnungen über Zeitfenster, Strategien und Kostenstufen stimmen in allen drei Komponenten auf CSV-Rundung überein.

```sh
python study145.py /tmp
python -m unittest test_*13[05].py test_*14[05].py
python cross145.py /tmp
```
