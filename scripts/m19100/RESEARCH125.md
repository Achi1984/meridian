# M19.121–125 · ALGO-Einstiege und unabhängige Short-Signale

**Kein Wechsel der Paperregeln.** Der Erholungsfilter M19.123 erfüllt 2026 bei beiden Kostenstufen die Bedingungen für OI und Adaptive. Das Ergebnis beruht auf nur elf Trades je Konto und hält im Mehrjahrestest nicht. Der Kontrollzeitraum 2027 bleibt gesperrt.

[Vorabplan #2690](https://github.com/Achi1984/meridian/issues/2690) · [Filter](filters125.csv) · [Kombinationen](combine125.csv) · [Frühere Short-Strategie](weekly125.csv) · [Zusatzdiagnose](stress125.csv)

## Einstiege

Für das Signal t werden ausschließlich bis t abgeschlossene Binance-Perpetual-Kerzen verwendet. ALGO-Einstieg in Minute fünf. Der ungefilterte Ausstiegstakt bleibt für dasselbe Signal eingefroren. Nach der Filterung erfolgt eine neue Kontosimulation mit höchstens einer Position. Die Tests bauen auf bereits untersuchten Jahren und den Beobachtungen aus M19.116 auf.

- M19.121 lässt einen Trade aus, wenn mindestens zwei Bedingungen vorliegen. Die Bedingungen sind positive BTC-Rendite, positive ETH-Rendite und mindestens drei steigende Coins unter ADA, DOGE, SOL und XRP, jeweils über 24 Stunden.
- M19.122 verlangt zusätzlich eine höhere ALGO-Rendite als bei BTC und ETH.
- M19.123 prüft eigenständig, ob die durchschnittliche 24-Stunden-Rendite von BTC und ETH vor einer Stunde negativ war und seitdem beide Kurse gestiegen sind.

Adaptive, 1.000 USDT, 14 Basispunkte je Seite inklusive modellierter Slippage, zuzüglich Funding. Beträge in USDT. Je Zeitraum eigener Kontostart. Rest nach nachträglicher Entfernung der fünf höchsten Netto-Wochensummen ohne Wiederanlage. Die Tabelle verwendet UTC-Verkaufswochen.

| Variante | Trades 2026 | Netto 2026 | Rest 2026 | Netto 2024–26 | Rest 2024–26 |
|---|---:|---:|---:|---:|---:|
| Ungefiltert | 26 | 92,05 | −49,85 | 801,04 | 118,40 |
| M19.121 | 11 | 110,27 | −1,16 | 542,54 | 152,83 |
| M19.122 | 7 | 19,99 | −7,45 | 264,62 | −9,26 |
| M19.123 | 11 | 126,66 | 12,97 | 200,50 | −126,76 |

OI mit M19.123 erzielt 2026 bei 14 bp +119,30 mit +2,65 Rest. Ab 2024 bleiben nach Wochenausschluss −106,31. M19.121 senkt bei OI den realisierten Drawdown ab 2024 von 7,67 auf 5,60 %, erhält aber nur 72,6 % des Nettogewinns. Bei Adaptive sind es 67,7 %. Die relative Stärke reduziert die Fallzahl auf nur sieben Trades 2026.

## M19.124 und M19.125

Für den unabhängigen Short zählen die fünf OKX-Märkte ADA, DOGE, ETH, SOL und XRP. Täglich um 00:15 UTC nur den Vortagessieger bei mindestens 5 % Tagesgewinn und nicht positiver Rendite der letzten vier Stunden shorten. Bei Gleichstand alphabetisch. Kein Nachrücken. Ausstieg nach zwölf Stunden. Funding um 08:00 UTC mit Short-Vorzeichen, rechnerische Teilmengen, kein Hebel. Die Kontrolle verzichtet auf die Vierstundenbedingung. Die 15-Minuten-Opens berücksichtigen keine tatsächliche Tiefe oder Mindestlose.

Die Short-Regel erzielt 2026 bei doppelten Kosten mit 16 Trades +125,30, ohne die fünf besten Wochen −43,52. Über 74 Trades ab 2024 beträgt das Netto −52,69. Der Short liefert 2026 in drei von zehn Adaptive-Verlustwochen Gewinn, in zwei Verlust und in fünf keinen Beitrag. Die Summe in diesen Wochen ist +92,00 USDT auf dem separaten Short-Konto.

Gleiche Budgets je Hälfte mit insgesamt 1.000 USDT, Kapitalbindung bis zum Ausstieg. Kombinationen mit ungefiltertem Adaptive, doppelte Kosten, 2026 bis 20. Dezember.

| Zweite Hälfte | Netto | Rest | Realisierter Drawdown |
|---|---:|---:|---:|
| M19.124 | 109,30 | 4,79 | 2,79 % |
| Short ohne Vierstundenbedingung | −2,36 | −106,26 | 10,17 % |
| SOL OI | 18,67 | −75,31 | 7,13 % |
| DOGE OI | 36,32 | −69,97 | 8,84 % |
| BTC-Wochentrend | −25,75 | −156,42 | 13,17 % |
| Unverzinste Reserve | 46,02 | −24,93 | 4,99 % |

Der Adaptive-Short-Mix kommt ab 2024 nur auf +381,85 bei 16,55 % Drawdown gegenüber +801,04 bei 7,99 % für Adaptive. Die Drawdowns beruhen auf geschlossenen Positionen. Zwischenzeitliche Verluste können höher liegen.

**M18.25 separat.** [Originalwochen](https://github.com/Achi1984/meridian/blob/d0a976144cefa6964a595cb68ed1baabe8f3a324/scripts/m1825/weekly1.csv) aus dem früheren Drei-Platz-Short, alphabetische Zuordnung. m1825_input.csv enthält week und c1/c2/c3_all_alpha, genutzt werden die ersten beiden Kostenstufen mit unverändertem Funding. Lineare Halbierung beider Wochenbeiträge statt Neusimulation der Einzelfills. ALGO startet am ersten gemeinsamen Montag neu. Der M18.25-Ausschnitt 2026 stammt aus dem fortlaufenden Konto. peer_n bezeichnet hier Kalenderwochen. Kein direkter Vergleich des wöchentlichen Drawdowns mit dem Drawdown nach Einzelabschlüssen.

Vom 05.01. bis 29.11.2026 liefert der Altcoin-Short in sieben von zehn Adaptive-Verlustwochen positive Beiträge. Der Mix erzielt +29,08, nach Entnahme der fünf stärksten Wochen −54,13. Ab 01.01.2024 sind es +493,21 bzw. +144,32. Letzte zugelassene M18.25-Einstiege am 24.11.2026. Die zusätzliche Rechnung bis 22.11. vermeidet die verkürzte Schlusswoche und ändert die Beurteilung nicht.

## Belastbarkeit

Die Kriterien gelten jeweils für den Zeitraum ab 2024 und das Teiljahr 2026 bei 7 und 14 bp. Beide Reste nach Ausschluss eigener bzw. ungefilterter ALGO-Spitzenwochen müssen positiv sein, der eigene Rest muss die Basis übertreffen, der Drawdown darf nicht steigen und 90 % des Basisnettos müssen erhalten bleiben. passes bezeichnet nur eine Einzelzeile. Kein Kandidat besteht alle Vergleiche.

Die [nachträgliche Diagnose #2693](https://github.com/Achi1984/meridian/issues/2693) betrachtet Adaptive mit jährlichem Neustart. Bei 15 bp und sechs entfernten Wochen bleiben 2026 bei M19.123 +3,08, beim Short-Mix −11,18 USDT. 2024 und 2025 ist der Rest des Erholungsfilters schon bei fünf entfernten Wochen und 14 bp negativ. 2025 bleiben dabei nur zwei aktive Wochen. Es gibt keine unabhängige Bestätigung.

## Reproduktion

Python, NumPy und die lokalen unveränderten Archive aus M19.120. Keine 2027-Daten. Zwei identische Berechnungen der drei Haupttabellen. Claude prüft die drei Regeln unabhängig an 85 historischen und 177.147 synthetischen Fällen. Die Kontrolle für M18.25 verwendet eine getrennte Dezimalrechnung.

    python -m unittest test_filters125 test_short125
    python filters125.py /tmp
    python combine125.py /tmp
    python stress125.py /tmp
    python check125.py /tmp
    PYTHONPATH=/path/research/m19125_claude python cross125.py
