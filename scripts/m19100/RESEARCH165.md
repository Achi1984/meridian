# M19.161–165 · Verkaufen bei P-Formation und sinkendem Open Interest?

**Entscheidung vom 26.12.2026** Keine neue Regel aktivieren. Der Zusatz zu M19.153 bringt ALGO 53,44 USDT mehr, aber der gesamte Vorteil stammt aus den bereits bekannten fünf Fällen. Die fünf anderen Märkte liefern zwölf geänderte Verkäufe mit sechs Verbesserungen. Kein Test besteht alle sechs Pflichtvergleiche.

[Vorabplan](https://github.com/Achi1984/meridian/issues/2732) · [Prüfmatrix](gates165.csv) · [Konten](scores165.csv) · [Geänderte Verkäufe](changes165.csv) · [Signale](signals165.csv)

## M19.161 und M19.163 · Getrennte Ausstiegstests

In beiden Fällen zählt ausschließlich der erste M19.138-Treffer nach 60, 120 oder 180 Minuten ab Signal. Der OKX-Schluss liegt über dem Einstieg, das jüngste 30-Minuten-Volumen fällt gegenüber der vorherigen halben Stunde und das Binance-OI sinkt von k−35 auf k−5 Minuten. Die Steuerung verwendet nur abgeschlossene Kerzen.

- M19.161 verkauft bei der P-Formation aus M19.156. Auf einen zweistündigen Aufwärtsimpuls folgt eine engere zweistündige Spanne vollständig oberhalb der Impulsmitte. Keine zusätzliche POC-Schwelle.
- M19.163 verkauft bei einem strikt niedrigeren Anteil aggressiver Käufer am Binance-Perpetual-Volumen in den letzten 30 Minuten gegenüber den 30 Minuten davor. Die absolute Höhe ist unerheblich.

ALGO Adaptive, 1.000 USDT, 29.01.2024 bis einschließlich 20.12.2026. Netto in USDT bei 14 Basispunkten je Seite plus Funding. Drawdown auf realisierte Verkäufe. Offene Verluste können höher liegen.

| Regel | Geänderte Verkäufe gegenüber Bezug | Netto | Ohne fünf beste Wochen | Drawdown |
|---|---:|---:|---:|---:|
| Adaptive | – | 716,19 | 60,02 | 8,49 % |
| M19.161 gegen Adaptive | 5 | 773,08 | 116,31 | 8,45 % |
| M19.163 gegen Adaptive | 13 | 620,02 | 11,62 | 9,12 % |
| M19.153 | 10 | 767,67 | 118,44 | 8,49 % |
| M19.153 plus P | 4 | 821,11 | 171,42 | 8,45 % |
| M19.153 plus sinkender Käuferanteil | 10 | 661,70 | 58,89 | 9,10 % |
| M19.153 plus beide Bedingungen gleichzeitig | 0 | 767,67 | 118,44 | 8,49 % |

Die fünf bekannten P-Verkäufe brachten bei den ursprünglichen Mengen 55,89 USDT. In M19.161 kommen durch veränderte spätere Positionsgrößen etwa 1 USDT hinzu. M19.153 hat einen dieser fünf Verkäufe bereits vorgenommen. Bei Unterdrückung des Zusatzsignals in den fünf bekannten Fällen bleibt der Gewinn von M19.153 unverändert bei 767,67 USDT. Die Konten behalten dabei sämtliche Einstiege und ihre regulären Ausstiege. Diese Sensitivität ist in der Tabelle mit suppressed=True gekennzeichnet.

## M19.162 · Sind es geschlossene Shorts oder neue Käufe?

Für diese separate Diagnose wählen wir den ersten profitablen Zeitpunkt mit sinkendem Volumen unabhängig von der OI-Richtung. Dann verlangen wir eine positive Binance-Rendite in der letzten halben Stunde und einen aggressiven Kaufanteil über 50 %. Erst danach vergleichen wir die OI-Mengen. Die folgende OKX-Stundenrendite ist eine nachträgliche Kursbeobachtung vor Kosten. Sie geht in keine Entscheidung ein.

| Gruppe | OI | Fälle | Positive Folgestunde | Mittel | Median |
|---|---|---:|---:|---:|---:|
| ALGO | fällt | 15 | 7 | +0,844 % | −0,048 % |
| ALGO | steigt | 10 | 5 | +0,303 % | +0,153 % |
| Fünf weitere Märkte | fällt | 31 | 11 | −0,219 % | −0,280 % |
| Fünf weitere Märkte | steigt | 38 | 13 | −0,104 % | −0,246 % |

Bei ALGO und fallendem OI zieht eine einzelne Stunde mit +8,29 % den Mittelwert nach oben. Der Median ist leicht negativ. Sinkendes OI bei steigenden Kursen ist mit dem Schließen von Shorts vereinbar. Steigendes OI zeigt zusätzliche offene Kontrakte. Weder die Handelsabsicht noch die Zuordnung einzelner aggressiver Käufe lässt sich daraus ableiten. Es ergibt sich keine verlässliche Trennung für einen Handelsfilter.

[Alle 349 Beobachtungen](oi165.csv) · [Zusammenfassung nach Markt](summary165.csv). Ein DOGE-Fenster ohne Binance-Volumen am 28.10.2024 wurde bei der Käuferquote als unbekannt behandelt. Bei den 94 zugelassenen Beobachtungen fehlen keine OI-Werte. Die aus M19.155 bekannte DOGE-OI-Lücke am 16.02.2024 bleibt in der separaten Handelssimulation unverändert. Es wurden keine Werte geschätzt.

## M19.164 · Transfer ohne weitere Anpassung

Die ersten beiden Spalten sind Differenzen zu Adaptive, die letzten beiden zu M19.153. Fünf getrennte Konten mit je 1.000 USDT. Ausführung 15 Minuten nach dem Entscheid, in allen Varianten und Kontrollen identisch.

| Markt | M19.161 | M19.163 | M19.153 plus P | M19.153 plus sinkender Käuferanteil |
|---|---:|---:|---:|---:|
| SOL | −18,63 | −57,02 | 0,00 | +46,25 |
| XRP | +10,88 | +50,45 | +16,00 | +65,29 |
| ADA | −1,64 | +5,65 | −1,67 | +11,76 |
| DOGE | +4,60 | −0,56 | +11,33 | +23,20 |
| ETH | +10,91 | +20,46 | +10,91 | +13,75 |

Der sinkende Käuferanteil verbessert M19.153 in allen fünf Märkten. XRP und ADA bleiben insgesamt defizitär und alle fünf Konten bleiben ohne die fünf besten Wochen negativ. Die Märkte teilen sich Kalender und Phasenfilter. Die fünf Ergebnisse sind keine unabhängigen Bestätigungen.

[Zusätzlicher Verzögerungstest](delay165.csv). Bei identischer 15-Minuten-Verzögerung sinkt das ALGO-Ergebnis von M19.153 durch den Käuferfilter um 120,28 USDT. Der Gegensatz zu den anderen Märkten bleibt bestehen. Die P-Regel bringt bei dieser Verzögerung +55,61 USDT. Diese nachträgliche Diagnose verändert die vorab festgelegten Kriterien nicht.

## M19.165 · Gemeinsame Bewertung

Der erste volle Verkauf beendet die Position. Frühere Teilverkäufe bleiben erhalten, bei Gleichzeitigkeit hat der volle Verkauf Vorrang. Gebühren, Funding und Losgrößen wie in [M19.155](RESEARCH155.md). Zeitgleich frei werdende Plätze stehen vor neuen Käufen zur Verfügung. Die Einzelbeiträge in changes165 enthalten die jeweils tatsächliche simulierte Menge. Abweichungen zur Kontodifferenz können durch Größenänderungen bei späteren Trades entstehen.

M19.153 plus P besteht fünf von sechs Vergleichen auf ALGO Adaptive. 2024–25 verbleiben bei doppelten Kosten ohne die fünf besten Wochen +32,00 USDT, 2026 jedoch −24,76 USDT. Jeder Zeitraum streicht die eigenen fünf Wochen nach UTC-Verkaufszeit, ohne die Konten neu zu simulieren. Daher sind die Restsummen nicht addierbar.

Die Pflichtvergleiche verlangen für Gesamtzeitraum, 2024–25 und 2026 bei 7 und 14 Basispunkten je Seite jeweils positives Netto und mindestens 90 % der Kontrolle, keinen höheren realisierten Drawdown und positiven Rest ohne die eigenen und ohne die besten fünf Kontrollwochen. Der eigene Rest muss die Kontrolle übertreffen. Einzeljahre ergänzend. 630 reguläre Läufe, 200 Ausschlussläufe und 70 Verzögerungsläufe. Die historische Stichprobe wurde bereits untersucht. 2027 bleibt gesperrt. Es gibt keine Aktivierung und keine gemessenen Paper-Fills in diesem Vergleich.

## Reproduktion

Mit eingefrorenen Archiven unter /tmp aus scripts/m19100 ausführen. Für die optionale Gegenprobe ref165.py aus [Claude-Auftrag #2733](https://github.com/Achi1984/meridian/issues/2733) auf PYTHONPATH legen. 1.287 übereinstimmende Verkaufspläne aus 349 historischen und 80 synthetischen Fällen für je drei Regeln. Diese Prüfung umfasst die Reihenfolge und Sollanteile vor Mengenrundung.

```sh
python study165.py /tmp
python delay165.py /tmp
python -m unittest test_*13[05].py test_*14[05].py test_*15[05].py test_*16[05].py
python cross165.py
```
