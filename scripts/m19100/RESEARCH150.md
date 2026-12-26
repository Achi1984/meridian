# M19.146–150 · Hält der Trend nach einem Rückgang des Open Interest?

**Entscheidung vom 26.12.2026** Adaptive unverändert lassen. Keine der 16 Varianten besteht mehr als zwei der sechs Pflichtvergleiche. Der auffälligste Teilbefund beruht auf vier frühen Verkäufen in Bärenphasen. Das reicht für eine weitere Prüfung, eine Übernahme wäre verfrüht.

[Vorabplan](https://github.com/Achi1984/meridian/issues/2717) · [280 Kontoläufe](scores150.csv) · [Bestehensmatrix](gates150.csv) · [Einzelbeiträge](events150.csv) · [Marktphasen](phase150.csv)

## M19.146 bis M19.148 · Welcher Verkauf lohnte sich?

Ausgangspunkt ist der erste M19.138-Treffer nach 60, 120 oder 180 Minuten ab Signal. ALGO liegt über dem Einstieg, das Binance-OI sinkt und das OKX-Volumen nimmt ab. Bei Verzicht auf den Verkauf gilt der bisherige Adaptive-Ausstieg. Es gibt keinen zweiten Versuch. Beobachtungen stammen aus abgeschlossenen 15-Minuten-Kerzen der Binance-Perpetuals, jeweils zwei pro Vergleichsfenster.

- M19.146 hält bei positiver ALGO-Rendite über 30 Minuten und mehr als 50 % aggressiven Käufen am ALGO-Volumen (A). Andernfalls verkauft die Regel.
- M19.147 verkauft erst bei negativer Rendite und einem Kaufanteil unter 50 %, der gegenüber den vorherigen 30 Minuten gesunken ist (B).
- M19.148 hält bei A oder zunehmender Marktbreite (C). Mindestens drei von ADA, DOGE, ETH, SOL und XRP müssen über die letzten 30 Minuten gestiegen sein und die Zahl der gestiegenen Märkte muss die der vorherigen 30 Minuten übertreffen.

Von 83 möglichen Signalen erfüllten 37 die OI-Bedingungen. Im ursprünglichen Adaptive-Konto waren davon 35 handelbar. Bei unveränderten Kontrollmengen und 14 Basispunkten je Seite ergibt sich für M19.146 folgender Vorteil gegenüber dem regulären Verkauf. Die Phasen stammen aus den letzten 28 abgeschlossenen UTC-Tagen vor dem Einstieg.

| Marktphase | OI-Treffer | Früh verkauft | Davon besser | Differenz USDT |
|---|---:|---:|---:|---:|
| Bär | 9 | 4 | 4 | +42,08 |
| Seitwärts | 22 | 11 | 5 | −107,37 |
| Bulle | 4 | 2 | 0 | −66,19 |

Die vier Bärenmarktverkäufe betreffen den 02.03.2025, 18.06.2026, 29.11.2026 und 06.12.2026 (Einstiegsdaten UTC). Ohne den absolut größten Beitrag bleiben +26,31 USDT. In Seitwärtsphasen wechselt das Vorzeichen ohne den größten Beitrag auf +19,46. Eine auf Bärenphasen begrenzte Strategie war kein vorab festgelegter Kontotest.

Die Phasentabelle verwendet Mengen des durchlaufenden Kontrollkontos. Der Kontovergleich berechnet dagegen verfügbare Plätze und Positionsgrößen nach jeder Ausführung neu. Daher hat M19.146 im Gesamtkonto 18 frühe Verkäufe einschließlich eines nachgerückten Trades. Die Spalte delta_parent in der Kontotabelle vergleicht M19.146–148 mit dem ungefilterten OI-Verkauf und M19.149 mit dem bisherigen Teilverkauf.

### Zusatzdiagnose zum 60-Minuten-Verkauf

Der in M19.143 beobachtete Wechsel bleibt auch innerhalb beider Gruppen bestehen. Die [Aufteilung nach Zeitpunkt](timing150.csv) nutzt dieselben Mengen wie die Phasentabelle. Positive Differenzen bedeuten, dass der frühere Verkauf besser gewesen wäre.

| Kaufstärke nach 60 Minuten | Früher besser 2024–25 | Differenz USDT | Früher besser 2026 | Differenz USDT |
|---|---:|---:|---:|---:|
| A bestätigt, M19.146 hält | 0/5 | −128,98 | 3/3 | +18,86 |
| A fehlt, M19.146 verkauft | 1/5 | −176,75 | 2/2 | +19,75 |

Damit vermied die Regel fünf ungünstige Verkäufe in der früheren Periode, ließ aber 2026 drei günstige Verkäufe aus. Diese nachträgliche Aufteilung verändert keine Handelsregel.

## M19.149 · Was bringt eine dynamische Restposition?

Nach 120 Minuten verkauft M19.139 die auf zehn ALGO abgerundete Hälfte, falls ALGO über dem Einstieg liegt und BTC und ETH über ihrem jeweiligen Signalschluss stehen. Nur nach diesem Teilverkauf prüft M19.149 ab Minute 240 stündlich, ob A und C gleichzeitig gelten. Beim ersten Fehlschlag wird verkauft, spätestens nach 480 Minuten zuzüglich Ausführungsverzug. Bei Adaptive änderte sich der letzte Verkauf bei sieben gemeinsamen Positionen. Eine weitere Position rückte nach. Der Kontogewinn lag 29,86 USDT unter dem bisherigen Teilverkauf.

## M19.150 · Gemeinsame Bewertung

29.01.2024 bis einschließlich 20.12.2026. Adaptive mit 1.000 USDT, doppelte modellierte Kosten von 14 Basispunkten je Seite und zusätzlich Funding. Drawdown aus realisierten Verkäufen. Offene Verluste können höher liegen.

| Ausstieg | Netto USDT | Ohne beste fünf Wochen | Drawdown |
|---|---:|---:|---:|
| Adaptive | 716,19 | 60,02 | 8,49 % |
| M19.138 OI ohne Zusatzfilter | 455,58 | −4,55 | 9,87 % |
| M19.146 Kaufstärke | 594,32 | 77,14 | 10,79 % |
| M19.147 Verkaufsdruck | 667,39 | 46,12 | 9,09 % |
| M19.148 Kaufstärke oder Marktbreite | 582,96 | 65,33 | 12,45 % |
| M19.139 Teilverkauf | 687,82 | 101,18 | 8,51 % |
| M19.149 Neuer Restverkauf | 657,96 | 89,37 | 9,81 % |

2026 halfen bei M19.146 alle fünf frühen Verkäufe. Der Kontogewinn stieg von 92,05 auf 143,61 USDT. Ohne die fünf besten Wochen blieben −20,86 USDT. 2024–25 sank der Kontogewinn von 624,03 auf 450,60 USDT. Die historische Stichprobe wurde bereits mehrfach untersucht.

Die vier Konten aus [M19.145](RESEARCH145.md) verwenden gleiche nominale Limits je Vergleich. Die Pflichtzeiträume Gesamt, 2024–25 und 2026 müssen bei 7 und 14 Basispunkten jeweils alle Bedingungen erfüllen. Positives Netto von mindestens 90 % der Kontrolle, kein höherer realisierter Drawdown, positiver Rest ohne eigene und ohne Kontroll-Top-5-Wochen sowie besserer eigener Rest als bei der Kontrolle. Einzeljahre ergänzend. Die Woche richtet sich nach dem ISO-Verkaufszeitpunkt UTC. Wochenausschlüsse führen zu keiner Neusimulation.

Einstieg und Ausführung folgen [M19.140](RESEARCH140.md). Historische Minutenpreise bilden weder die tatsächliche Veröffentlichungslatenz noch garantierte Füllungen ab. Im Beobachtungsslot 22:45 Uhr Wien am 26.12.2026 waren keine abgeschlossenen Vergleichspaare vorhanden. 2027 bleibt gesperrt.

## Reproduktion

In scripts/m19100 mit den eingefrorenen Archiven unter /tmp ausführen. Für die optionale Gegenprobe ref150.py aus [Claude-Auftrag #2718](https://github.com/Achi1984/meridian/issues/2718) auf PYTHONPATH legen. Alle drei Flags stimmen an 141 unterschiedlichen Zeitpunkten überein. Darunter sind auch spätere mögliche Prüfpunkte, die bei vorzeitigem Verkauf ungenutzt bleiben. Die Gegenprobe prüft die Logik auf denselben Eingaben.

```sh
python study150.py /tmp
python -m unittest test_*13[05].py test_*14[05].py test_*150.py
python cross150.py /tmp
```
