# M19.196–200 · Wann lohnt sich der Einstieg nach einem Rückgang?

**Keine Freigabe.** M19.198 senkt den realisierten Drawdown und begrenzt den früheren Verlust. Der Filter streicht jedoch fast alle Seitwärtstrades. Für einen stabilen Auswahlvorteil fehlt der Nachweis. Die vorab festgelegten Filter wurden einzeln getestet. Kein Kombinieren oder Nachjustieren.

[Vorabplan #2765](https://github.com/Achi1984/meridian/issues/2765) · [104 neue Läufe](scores200.csv) · [Einzelsignale](detail200.csv) · [Diagnose](diagnosis200.csv) · [Hürden](gates200.csv)

## Vergleich mit doppelten Kosten

Netto in USDT bei 1.000 Startkapital und 14 Basispunkten je Seite einschließlich modellierter Slippage plus Funding. Früh ab 29.01.2022 bis Ende 2023, später ab 29.01.2024 bis einschließlich 30.11.2026. Nur der variable Anteil wechselt die Börse. Der Drawdown basiert auf Verkäufen. Offene Verluste können höher liegen.

| Regel | Binance früh | Binance später | OKX später | OKX ohne Top 5 | OKX Drawdown |
|---|---:|---:|---:|---:|---:|
| M19.183 Rotation | −267,79 | 1.236,30 | 1.244,43 | 501,65 | 12,71 % |
| M19.196 Phasenfilter | −408,88 | 1.034,09 | 1.029,98 | 287,20 | 11,54 % |
| M19.197 Kurserholung | −169,11 | 1.062,18 | 1.108,87 | 372,08 | 21,20 % |
| M19.198 Marktbreite und Stärke | −81,15 | 1.170,97 | 1.165,17 | 426,97 | 10,23 % |
| M19.199 Long/Short-Paar | −135,81 | 893,22 | 896,91 | 159,39 | 21,12 % |

Alle Änderungen betreffen nur die Seitwärtssignale von M19.183. Entscheidung nach abgeschlossener UTC-Tageskerze, Einstieg um 00:15 UTC für 24 Stunden. Ohne passendes Signal bleibt der Anteil frei. Das Modell unterstellt verfügbare Ausführung zum modellierten Kurs. Die fünf besten Verkaufswochen werden nachträglich entfernt, die Positionsgröße bleibt unverändert.

## M19.196–198 · Signalqualität

- **196** Bei negativer 7-Tage-Phase (Bär) trotz 28-Tage-Seitwärtsphase aussetzen. In 12 von 53 ausgesetzten OKX-Fällen wechselte die langsame Phase binnen sieben Tagen zu Bär, bei den zugelassenen in 19 von 56. Die schnelle Warnung trennte die Gruppen in der falschen Richtung. Die Folgewoche dient nur der Diagnose.
- **197** Die letzte Vierstundenrendite muss positiv und höher als die vorangegangene sein. Dieser Preisvergleich misst keinen tatsächlichen Verkaufsdruck. 18 der 35 zugelassenen OKX-Trades verloren Geld. Auf 500 USDT je Einstieg normiert ergaben sie −36,57 USDT.
- **198** Mindestens drei der fünf Märkte müssen über vier Stunden steigen. Der ausgewählte Coin muss den Median übertreffen. Auf OKX blieben 12 von 109 Signalen, davon acht Gewinne. Bei konstant 500 USDT ergaben sie zusammen +18,64 USDT. Die 97 ausgelassenen brachten +79,38 USDT. Im früheren Zeitraum verloren die 18 zugelassenen −62,48 USDT. Der frühere geringere Verlust kann allein durch geringere Beteiligung mitbedingt sein.

## M19.199–200 · Paar und Vergleich

An jedem Seitwärtssignal jeweils die Hälfte des variablen Nominals long im stärksten und short im schwächsten der fünf Märkte über vier Stunden. Gleicher Startwert in USDT garantiert keine Neutralität gegenüber Marktrisiko. Beide Seiten zahlen Kosten. Funding wird mit entgegengesetztem Vorzeichen erfasst. Der gemeinsame Verkauf erlaubt die Abrechnung als Mittel der beiden Nettorenditen.

[M19.200 umfasst 14 vergleichbare Modelle](leaders200.csv) und [sieben ALGO-Ausstiegsregeln](exits200.csv), darunter gemeinsame Kontrollen. [Abdeckung und Grenzen](COVERAGE200.md). M19.153+P erreicht im jüngeren Gesamtlauf +753,94 USDT und +104,25 ohne Top 5 gegenüber +707,47 und +58,23 bei M19.153. Früh bleibt 153+P mit +75,95 hinter +100,38. Ohne Top 5 liegen beide bei −223,74.

M19.198 besteht acht von 14 Prüfungen gegenüber 50/50 und keine gegen ALGO oder die Rotation. 2026 bis November erreicht M19.198 auf OKX +68,31 USDT, nach Abzug der fünf besten Wochen −55,72. Alle anderen neuen Regeln scheitern ebenfalls. Die Zeitfenster und Börsen sind keine unabhängigen Wiederholungen.

## Kontrolle und Reproduktion

78 bestehende Vergleichsläufe anhand der gespeicherten Werte geprüft. 55.460 Einzelrenditen gegen vorhandene Modelle abgeglichen. Die [Claude-Referenz](https://github.com/Achi1984/meridian/issues/2766) stimmt bei allen 310 Seitwärtsentscheidungen einschließlich der Paarauswahl überein. Copilot-Zuweisung #2767 mit HTTP 403 abgewiesen. Separate Codex-Arbeiten zu Daten, Vergleich und externen Journalen. Keine Betriebsänderungen oder Daten aus 2027.

Mit den M19.195-Archiven aus scripts/m19100 ausführen. [Externe Journale](SOURCES200.md) und [BTC-Replikation](BTC200.md) verwenden getrennte Eingaben.

```sh
python study200.py /tmp
PYTHONPATH=../../research/m19200_claude python cross200.py /tmp
python leaders200.py
python exits200.py /tmp
python -m unittest test_*200.py
```
