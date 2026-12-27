# M23.151–200 · Was bringt die Wiederanlage?

**24 Stunden bleiben die Referenz.** Im vorab festgelegten [Plan #3025](https://github.com/Achi1984/meridian/issues/3025) besteht keine neue Variante den Robustheitstest. Reine Archivstudie von Januar 2022 bis November 2026. Keine Aktivierung, keine Änderung an Paperbots. 2027 bleibt gesperrt.

## 151–170 · Zwei Verwendungen derselben freien Mittel

Bei einem Rotationsbudget von 100 USDT wird wie in #3024 ein nach 24 Stunden positiver Trade zum folgenden Viertelstundenbeginn halbiert. Die Restposition läuft bis Stunde 72. Bei nicht positivem Ergebnis wird alles nach 24 h 15 min verkauft. Trifft nach 24 oder 48 Stunden ein verdrängtes Signal für einen anderen Coin ein, wird nach dem Verkauf am nächsten Viertelstundenbeginn entweder dieser Coin (new) oder im Kontrolllauf der bisherige Gewinner (old) gekauft. Ende ist 24 Stunden nach dem neuen Signal, also nach 23 h 45 min Haltedauer. Kein weiterer Teilverkauf der Zusatzposition.

Jeder Vergleich erhält denselben Betrag, maximal 50 USDT. Beide Konten führen getrennte Erlöse aus dem Teilverkauf und schon beendeten Zusatzgeschäften. Der kleinere verfügbare Betrag nach Berücksichtigung der Kaufgebühr begrenzt beide. Das ist eine gepaarte Simulation mit zwei Buchführungen. Gleicher Kapitaleinsatz und gleiche Dauer garantieren keine identische Volatilität. Die Kontrollvariante handelt bewusst erneut und zahlt Gebühren. Das reine Weiterhalten (win72) vermeidet diese Umbuchung.

[Einzelgeschäfte](detail.csv) nach Kosten und Funding. Auf OKX brachten die 27 Zusatzkäufe im neuen Coin 12,04 USDT, im bisherigen 39,34 USDT. Die Differenz von −27,30 bleibt bei doppelten Kosten mit −27,32 praktisch gleich. Die spätere eigenständige Binance-Reihe ergibt −28,12, die frühe Reihe 2022–23 dagegen +5,05 und bei doppelten Kosten +0,76. Die Reihen überschneiden sich, insbesondere die Neubewertung der OKX-Signale auf Binance (reprice). 193 Paare umfassen beide Kostenstufen und sind keine unabhängigen Ereignisse.

## 171–180 · Zeitliche Konzentration

[Jahre und BTC-Phase bei Zusatzkauf](pairs.csv) ordnen den Konflikt nach den letzten beiden abgeschlossenen UTC-Tagen von BTCUSDT ein. Auf OKX bei 7 Basispunkten je Seite entsteht 2024 ein Nachteil von 29,44 USDT für den neuen Coin, 2025 ein Vorteil von 2,18 und 2026 bis November ein Nachteil von 0,04. Nach positivem BTC-Tag beträgt die Differenz insgesamt −25,88 USDT. Die drei größten Nachteile summieren sich auf 33,67 USDT. Der Median aller 27 Differenzen beträgt nur −0,03 USDT. Keine nachträgliche Filterwahl. [Ganze Zyklen](cycles.csv) verwenden den ursprünglichen Einstieg als Bezugszeitpunkt.

## 181–200 · Auslastung und Gesamtvergleich

[Konten](accounts.csv) starten mit 1.000 USDT, 7 bzw. 14 Basispunkten je Seite plus Funding. Keine Kreditaufnahme oder Wiederanlage über das Einsatzlimit. Ein Budget steht für reine Rotation, zwei für Rotation plus separaten ALGO-Platz, drei für die gemeinsame Vergabe aus #3024. ALGO behält seine festen Ausstiegszeiten. In allen Dreierläufen kollidiert jedes abgewiesene Signal mit demselben Symbol. Die Wiederanlage erzeugt dort kein einziges Zusatzgeschäft. Die Auswertung bricht ab, falls neue Daten erstmals einen echten Platzkonflikt im Dreiermodell auslösen.

OKX ab 29. Januar 2024 bis November 2026, je 100 USDT für Rotation und ALGO. Netto in USDT. Die letzte Spalte misst den Gewinn je 1.000 gebundenen USDT-Stunden.

| Modell | Netto | Doppelte Kosten | Max. Rückgang | Auslastung | Je 1.000 |
|---|---:|---:|---:|---:|---:|
| 24 h | 280,85 | 245,77 | 3,82 % | 9,09 % | 0,621 |
| Volle Gewinner bis 72 h | 364,86 | 340,10 | 3,58 % | 11,28 % | 0,650 |
| Hälfte ohne Wiederanlage | 252,49 | 227,87 | 3,61 % | 8,40 % | 0,604 |
| Hälfte plus bisheriger Coin | 291,82 | 265,29 | 3,59 % | 9,04 % | 0,648 |
| Hälfte plus neuer Coin | 264,52 | 237,97 | 3,58 % | 9,04 % | 0,588 |

Kapitalstunden integrieren das gebundene Einstiegsnominal, Auslastung bezieht sich auf die reservierten Budgets. Beide Wiederanlagen binden 450.128 USDT-Stunden. Bei drei Plätzen führt die volle Verlängerung mit 394,01 USDT, liegt je 1.000 USDT-Stunden mit 0,599 aber unter 24 h mit 0,621.

Rückgänge enthalten offene Nettowerte im 15-Minuten-Raster. Lücken (holes) werden ausgelassen. Das gemeinsame Konto ist ein Modell ohne Börsentransfers. Fünf beste Ursprungspositionen inklusive aller Zusatzgeschäfte und fünf beste tatsächliche Verkaufswochen werden jeweils separat entfernt. 99-%-Intervalle aus 10.000 zyklischen Vierwochenblöcken inklusive Nullwochen, Seed 2351, Zuordnung zur ursprünglichen 24-h-Verkaufswoche bzw. ALGO-Verkaufswoche. Auf OKX umfasst das Intervall für neu minus bisherig bei zwei Budgets −0,67 bis +0,12 USDT pro Woche. Auch das Intervall für volle Verlängerung gegen 24 h enthält null. Die frühe Reihe der vollen Verlängerung fällt ohne ihre fünf besten Zyklen auf −116,03 USDT.

## Reproduktion

Wie in #3024 absolute Pfade OLD, INPUT und DATA für M19-Module, Eingabe und verifiziertes Archiv exportieren. Im Modulordner mit Python ab 3.10, NumPy und pandas ausführen.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```

[Claude #3026](https://github.com/Achi1984/meridian/issues/3026) prüft die Nettoberechnung der Zusatzgeschäfte. [Copilot #3028](https://github.com/Achi1984/meridian/pull/3028) berechnet Kapitalstunden und Spitzenbindung unabhängig aus den Belegungszeiten. audit151.py rekonstruiert die 193 Paarungen einschließlich Beträgen und Ergebnis aus den Kursverläufen. 48 Referenzläufe werden gegen #3024 abgeglichen.
