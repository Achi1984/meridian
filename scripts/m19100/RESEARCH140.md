# M19.136–140 · Wann lohnt sich ein früherer ALGO-Ausstieg?

**Entscheidung vom 26.12.2026** Keine der 18 Änderungen erfüllt den [vorab festgelegten Vergleich](https://github.com/Achi1984/meridian/issues/2707). Adaptive mit Teilverkauf verteilt das Ergebnis am besten über die Wochen, verfehlt aber die Drawdown-Grenze und bleibt in beiden Teilzeiträumen ohne die besten Wochen negativ. Keine Änderung der Paperbots.

## M19.140 · 29.01.2024 bis einschließlich 20.12.2026

Je 1.000 USDT, modellierte doppelte Kosten von 14 Basispunkten je Seite plus Funding. Gewinn in USDT. Drawdown aus realisierten Ergebnissen einschließlich Teilverkäufen. Offene Verluste können höher liegen.

| Variante | Netto | Ohne fünf beste Wochen | Drawdown |
|---|---:|---:|---:|
| Adaptive | 716,19 | 60,02 | 8,49 % |
| Adaptive mit Teilverkauf | 687,82 | 101,18 | 8,51 % |
| Adaptive mit OI und Volumen | 455,58 | −4,55 | 9,87 % |
| M19.123 Recovery | 130,39 | −148,31 | 10,72 % |
| Recovery mit Ausstieg bei fehlender Bestätigung nach 120 min | 175,66 | −90,79 | 5,34 % |
| Recovery und Short je 50 % | 36,52 | −135,85 | 16,07 % |
| Derselbe Mix mit 120-min-Regel | 54,64 | −123,58 | 15,15 % |

Bei Adaptive mit Teilverkauf sinkt der Anteil der fünf besten Wochen am Nettogewinn von 91,6 % auf 85,3 %. Bei einfachen Kosten steigt der Rest von 151,02 auf 192,51 USDT. Die Teilperioden mit doppelten Kosten ergeben ohne die jeweils besten Wochen −23,85 USDT für 2024–25 und −23,35 USDT für 2026. In den Teilperioden werden jeweils fünf Wochen entfernt, deshalb lassen sich die Ergebnisse nicht addieren.

## M19.136 und M19.137 · Bestätigen BTC und ETH die Erholung?

Beide Binance-Perpetual-Schlusskurse müssen zum Prüfzeitpunkt strikt über dem jeweiligen Schlusskurs am Signal t liegen. Getrennte Tests pro Zeitpunkt. Fehlt die Bestätigung, wird die ganze Position verkauft. Bei den zehn Recovery-Trades in Bärenphasen ergeben sich folgende Bestätigungen, gruppiert nach dem späteren Ergebnis der unveränderten Kontrolle bei 14 bp.

| Minuten seit t | Gewinner mit Bestätigung | Verlierer mit Bestätigung |
|---|---:|---:|
| 15 | 3/7 | 2/3 |
| 30 | 4/7 | 1/3 |
| 60 | 3/7 | 0/3 |
| 120 | 4/7 | 0/3 |

Auch nach zwei Stunden fehlen drei spätere Gewinner. Über alle Phasen reduziert die 120-Minuten-Regel den Recovery-Drawdown deutlich. Im separaten 2026-Lauf fällt der Gewinn aber von 126,66 auf 66,71 USDT.

## M19.138 und M19.139 · Gewinne sichern

- OI und Volumen. Nach 60, 120 und 180 Minuten muss der letzte abgeschlossene ALGO-Minutenkurs über dem Einstieg liegen. Das Binance-OI in ALGO muss von k−35 auf k−5 Minuten sinken und das OKX-Volumen der letzten 30 Minuten unter dem der vorherigen 30 Minuten liegen. Erster Treffer verkauft alles. Alle 249 Fenster waren vollständig. Recovery erzielt 2026 bei elf Positionen +142,01 USDT, ohne die fünf besten Wochen +38,14. 2024–25 ergeben 19 Positionen −181,96 USDT.
- Teilverkauf. Nach 120 Minuten bei demselben Kursgewinn und BTC/ETH-Bestätigung die Hälfte auf zehn ALGO abgerundet verkaufen. Der Rest folgt der bisherigen Adaptive-Regel einschließlich möglicher Verlängerung. Der Gewinnfilter prüft Bruttokurse, eine positive Nettoausführung ist nicht garantiert.

## Reproduktion und Grenzen

[210 Kontoläufe](scores140.csv) · [83 Signalpfade](signals140.csv) · [Bestätigungen je Marktphase](confirmation140.csv)

Einstieg t+5 Minuten. Frühere Verkäufe zum ersten gehandelten Minutenbeginn k+1 bis k+6, bei gleichzeitigen Signalen frühestens k+5. Historische Minutenkerzen simulieren die Ausführung. Warteschlange, tatsächliche Teilausführungen und Veröffentlichungslatenz der Archive bleiben unbekannt. Die letzte Beobachtung des Papervergleichs enthielt keine abgeschlossenen Vergleichspaare.

Verkäufe vor Käufen, ein Platz je Richtung, frei gewordene Plätze wieder belegbar. Im Mix bleibt M19.124 unverändert. Separate Kontostarts je Periode. Die fünf besten ISO-Wochen nach UTC-Verkaufszeit werden nachträglich aus der Summe entfernt, einmal pro Variante und einmal anhand der Kontrolle. Keine Neuberechnung der Positionsgrößen nach Wochenentfernung. Das Feld passed gilt je Zeile. Für eine Übernahme müssten Gesamtzeitraum, 2024–25 und 2026 jeweils bei 7 und 14 bp bestehen. 2024 und 2025 einzeln sind Zusatzdiagnosen. Alle 30 Kontrollläufe stimmen mit M19.130 überein. Bereits untersuchte Historie, keine unabhängige Validierung. 2027 bleibt ab 31.12.2026 23 Uhr UTC gesperrt.

Mit den eingefrorenen [M19.135-Daten](RESEARCH135.md) unter /tmp aus scripts/m19100 ausführen. Für den optionalen Abgleich ref140.py aus [Claude-Auftrag #2708](https://github.com/Achi1984/meridian/issues/2708) auf PYTHONPATH legen. 1.968 Long-Abrechnungen einschließlich 98 Teilverkäufen stimmen auf 0,00000001 USDT überein. Das sind wiederholte Simulationen derselben Signale. Der Abgleich prüft Mengen und Abrechnung, keine Signalqualität.

```sh
python exits140.py /tmp
python -m unittest test_*140.py
python cross140.py /tmp
```
