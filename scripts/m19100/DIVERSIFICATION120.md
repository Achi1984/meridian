# M19.116–120 · Woher kommt Diversifikation?

**Entscheidung am 26.12.2026** Die bisherigen ALGO-Paperkonten unverändert beobachten. Keine getestete Ergänzung erfüllt die [vorab festgelegten Anforderungen](https://github.com/Achi1984/meridian/issues/2684). Der effektive Kapitaleinsatz erklärt einen Teil des niedrigeren Drawdowns. Keines der Zusatzmodelle kompensierte 2026 zuverlässig die Verluste von Adaptive.

## M19.116 und M19.117 · Verlustwochen und Marktphase

[Diagnose und Filter](REGIME120.md) · [Verlustgruppen](loss120.csv) · [Filterergebnisse](regime120.csv)

Bei doppelten Kosten teilten OI und Adaptive 2026 zehn Verlustwochen. In diesen Wochen stiegen vor dem Signal im Mittel 82,5 % der vier Vergleichsmärkte, in den gemeinsamen Gewinnwochen 46,25 %. Die Stichprobe enthält nur zehn Wochen je Gruppe. Die Beobachtung begründet keinen Umkehrfilter. Ein- und Ausstiegsregeln bleiben unverändert.

## M19.118 · Transfer der ALGO-Regeln

Simuliertes Netto in USDT vom 01.01.2024 bis einschließlich 20.12.2026 bei 14 Basispunkten je Seite. Letzte Spalte nach Abzug der fünf stärksten eigenen Wochen von Adaptive.

| Markt | 240 Minuten | OI | Adaptive | Adaptive ohne Top 5 |
|---|---:|---:|---:|---:|
| SOL | +162,42 | +211,17 | +152,08 | −196,69 |
| DOGE | +10,16 | +114,16 | +114,64 | −258,07 |
| ETH | +31,78 | +4,26 | +24,17 | −66,08 |
| XRP | −218,12 | −304,95 | −266,59 | −411,69 |
| ADA | −299,78 | −355,47 | −340,57 | −494,20 |

Im separaten Jahr 2026 sind bei 14 Basispunkten alle 15 Markt-Regel-Kombinationen negativ. Auch SOL als stärkster OI-Transfer liefert dann −53,78 USDT. Die Märkte wurden durch die vorhandenen Archive vorgegeben. Die Mehrjahresrangfolge dient nur der Beschreibung.

Der historische Referenzbestand ist M19.86 (Archiv m199out2). Die Zuordnung M19.99 im Vorabplan bezeichnete irrtümlich den späteren ALGO-Ausführungsvergleich. Die Prüfung reproduziert 1.028 historische Trade-Kosten-Zeilen und alle 20 Kontosummen für Control und OI. Im neuen gemeinsamen Vergleich wird die Einstiegsgebühr vor der Größenberechnung reserviert, weshalb die Zahlen leicht abweichen.

Für die Übertragung gelten OKX-15-Minuten-Kerzen, Binance-Kaufdruck auf Spot und Perpetuals, Minuten-Open bei +5, Open Interest bei −5 und +235 Minuten sowie Funding nach Einstieg bis einschließlich Verkauf. Nach 240 Minuten verlängern OI und Adaptive nur bei steigender offener Kontraktzahl und Schlusskurs über Einstieg und Schlusskurs vor 30 Minuten. Adaptive prüft zusätzlich nach 300, 360 und 420 Minuten. Die Ausstiege erfolgen zu 15-Minuten-Opens. ALGO verwendet weiterhin den feineren M19.108-Zeitplan. Bei den Vergleichsmärkten sind Mengen anteilig modelliert. Historische Mindestlose, sekundengenaue Latenz, Liquidationsschwellen und Orderbuchtiefe werden nicht rekonstruiert.

## M19.119 · Unabhängigkeit prüfen

[Zusammenhang der Wochen](dependence120.csv) · [Kontenvergleich](portfolio120.csv)

2026, Adaptive als Bezug, 14 bp je Seite. Die Korrelation umfasst auch Wochen ohne Position. Die gemeinsame Korrelation verwendet nur Wochen mit beidseitig von null verschiedenen Ergebnissen.

| Quelle | Korrelation | Gemeinsame aktive Wochen | Positive Beiträge in 10 Verlustwochen | Netto dort |
|---|---:|---:|---:|---:|
| Fünf Altcoins, gleiche Teile | −0,112 | 14 | 2 | −25,86 |
| BTC-Spot-Trend | +0,031 | 5 | 0 | −69,47 |
| Long/Short-Paar, explorativ | +0,303 | 21 | 1 | −248,19 |

Die Beträge stammen aus separaten 1.000-USDT-Simulationen. Geringe Korrelation kann aus wenigen gleichzeitig aktiven Wochen entstehen. Der Korb gewann zweimal, verlor sechsmal und blieb zweimal ohne Beitrag. In der längeren Stichprobe steuerte BTC in den 24 Adaptive-Verlustwochen insgesamt +63,41 USDT bei, davon in fünf Wochen einen positiven Beitrag. Das Ergebnis hielt 2026 nicht.

- BTC kauft montags um 00:15 UTC bei positiver abgeschlossener Vorwoche und verkauft eine Woche später vor einem möglichen neuen Einstieg. Kein Zins auf Cash.
- [Zusatzprüfung #2687](https://github.com/Achi1984/meridian/issues/2687) wurde nach den ersten Ergebnissen separat festgelegt. Täglich um 00:15 UTC erfolgt ein Kauf des schwächsten und ein gleich großer Leerverkauf des stärksten Vortagesmarkts, jeweils für einen Tag. Gleiches Einstiegsnominal gewährleistet keine Beta-Neutralität. Der hohe tägliche Umsatz belastet das Ergebnis. Der Test bleibt explorativ.
- Bei beiden Quellen endet die letzte Position spätestens am 20.12.2026 um 23:45 UTC. 2026 startet mit neuem Konto und ohne offene Positionen. Vergangene Marktdaten für das erste Signal sind erlaubt.

## M19.120 · Risikogewichtung

Bei jedem Einstieg zählt das Ergebnis der letzten 13 vollständig abgeschlossenen UTC-Kalenderwochen je Quelle bei konstantem Nominal, einschließlich Nullwochen. Der Anteil ist invers zur Volatilität und auf 25 bis 75 % begrenzt. Bei Korrelation über 0,5 halbiert sich das Budget für neue Positionen. Bei unzureichender Historie oder konstanter Reihe gilt 50/50. Bestehende Positionen bleiben unberührt. Verkauf vor Kauf, höchstens 1.000 USDT bzw. der kleinere realisierte Kontostand, keine Kreditaufnahme. Die Referenzkonten für die Gewichte sind unabhängig von der Zuteilung. Der Drawdown verwendet realisierte Kontostände und kann offene Verluste unterschätzen.

| Adaptive 2026, 14 bp | Netto | Ohne eigene Top 5 | Realisierter Drawdown |
|---|---:|---:|---:|
| ALGO allein | +92,05 | −49,85 | 9,44 % |
| Halbes Budget, Rest Cash | +46,02 | −24,93 | 4,99 % |
| Korb 50/50 | +16,56 | −51,72 | 5,85 % |
| Korb dynamisch | +16,64 | −46,28 | 4,20 % |
| BTC dynamisch | −13,40 | −127,91 | 11,88 % |
| Paar dynamisch | −303,77 | −388,85 | 33,18 % |

Die Cash-Zeile ist eine ergänzende Kontrolle des Kapitaleinsatzes. Jede Variante müsste bei 7 und 14 bp in beiden Zeiträumen nach Entfernung der eigenen und der ALGO-Spitzenwochen positiv bleiben, den eigenen Rest gegenüber der ALGO-Basis verbessern, mindestens 90 % ihres Nettos behalten und den Drawdown nicht erhöhen. Wochenausschlüsse sind nachträgliche Summen ohne erneute Kapitalberechnung. Kein Echtgeldeinsatz und keine Änderungen an laufenden Konten.

## Reproduktion

Python mit NumPy, dieselben eingefrorenen Archive wie in M19.115 und zusätzlich m193, m195transfer, m199transfer und m199out2. Diese lokalen Roharchive sind nicht Teil des PR. Die 2027-Sperre gilt ab Mitternacht Wien. Die unabhängige [Claude-Referenz](https://github.com/Achi1984/meridian/actions/runs/52009001110) prüft 10.000 synthetische und 7.508 historische Gewichtungsaufrufe, einschließlich Wiederholungen. Sie validiert die Gewichtsformel. Die zeitliche Abgrenzung und Kapitalbindung werden separat getestet.

    python -m unittest test_regime120 test_transfer120 test_portfolio120 test_pairs120
    python regime120.py /tmp
    python transfer120.py
    python portfolio120.py /tmp
    PYTHONPATH=/path/research/m19120_claude python cross120.py /tmp
