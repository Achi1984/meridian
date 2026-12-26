# M19.171–175 · Zusätzliche Gewinnquellen neben ALGO

**Entscheidung vom 26.12.2026** M19.153 als Referenz beibehalten. Der Long-Ausbruch verdient in anderen Wochen Geld als ALGO. Das 50/50-Konto erzielt mehr Gesamtgewinn, zeigt aber einen höheren Drawdown und verliert 2026 fast den gesamten Vorteil der ALGO-Positionen. Der Short belastet das Ergebnis. Keines der drei Portfolios besteht alle sechs vorab definierten Vergleiche.

[Prüfplan](https://github.com/Achi1984/meridian/issues/2742) · [70 Kontoläufe](scores175.csv) · [Bestehensmatrix](gates175.csv) · [Gemeinsames Verkaufsjournal](journal175.csv)

## M19.171 · Was ging den stärksten Wochen voraus?

Die fünf größten Gewinne von M19.153 bei 14 Basispunkten je Seite stammen aus den ISO-Wochen 2024-W47, 2024-W48, 2025-W04, 2025-W09 und 2025-W28. Zusammen erreichten sie 649,23 USDT oder 84,6 % des Nettogewinns. Die 50 weiteren aktiven Verkaufswochen brachten zusammen 118,44 USDT.

| Merkmal in der abgeschlossenen Vorwoche | Vor den besten fünf | Vor den übrigen 50 |
|---|---:|---:|
| BTC positiv | 5 von 5 | 20 von 50 |
| BTC-Rendite, Median | +7,21 % | −0,93 % |
| ETH-Rendite, Median | +2,80 % | −1,98 % |
| Gestiegene Vergleichsmärkte, Median | 4 von 5 | 1 von 5 |
| ALGO-Perpetual-Umsatz auf Binance, Median | 797,69 Mio. USDT | 149,38 Mio. USDT |
| Tägliche Schwankung des BTC/ETH-Mittels, Median | 2,56 % | 2,46 % |

Am Montag der fünf Gewinnwochen klassifizierte M19.127 zweimal einen Bullenmarkt und dreimal eine Seitwärtsphase. Zwei Spitzenwochen folgten unmittelbar aufeinander. Die Merkmale beschreiben die Woche vor dem Verkauf. Sie können bei einem früheren Einstieg teilweise noch unbekannt gewesen sein. Die Strategie verwendet diese Diagnose für keine Handelsentscheidung.

[Einzelwochen](weeks175.csv) · [Gruppenstatistik](context175.csv)

## M19.172 und M19.173 · Eigenständige Signale

An 1.056 UTC-Tagesgrenzen vom 29.01.2024 bis zum 19.12.2026 wurden ADA, DOGE, ETH, SOL und XRP auf OKX geprüft. Die letzte vollständig abgeschlossene Tageskerze liefert das Signal. Der Signaltag selbst ist aus beiden Referenzfenstern ausgeschlossen.

- Long bei Schluss über dem höchsten Hoch der vorherigen 20 Tage. Bei mehreren Treffern gewinnt der prozentual stärkste Schlussausbruch.
- Short bei Überschreiten des höchsten Hochs der vorherigen sieben Tage und Schluss unter dieser Grenze sowie unter der Tageseröffnung. Bei mehreren Treffern gewinnt die prozentual größte Hochüberschreitung.
- Bei Gleichstand entscheidet die alphabetische Reihenfolge. Einstieg um 00:15 UTC. Verkauf bzw. Rückkauf nach 24 Stunden. An 27 Tagen traten beide Richtungen auf. Die Wochenrangliste spielte für die Auswahl keine Rolle.

## M19.174 · Überschneidungen und Verlustphasen

Bei doppelten Kosten waren ALGO und Long in 19 von 151 Wochen gemeinsam aktiv. Ihre Korrelation der wöchentlichen realisierten Ergebnisse beträgt −0,13 über alle Wochen und −0,27 über diese 19 Wochen. Der Long war in sieben der 24 ALGO-Verlustwochen aktiv und gewann in fünf. Zwei Wochen waren für beide negativ. Der Short verlor in acht Wochen gleichzeitig mit ALGO. In den ALGO-Verlustwochen betrug sein Gesamtbeitrag im separaten Konto −95,86 USDT.

Die fünf besten ALGO-Wochen und die fünf besten Long-Wochen überschneiden sich nicht. Im ergänzenden Stresstest wurden genau diese zehn Wochen aus dem 50/50-Konto entfernt. Dann bleiben −1,35 USDT bei doppelten und +121,07 USDT bei einfachen Kosten. Das ist ein anderer Test als die Streichung der fünf größten Gewinne des gemeinsamen Kontos. Die Umsätze und Positionsgrößen werden nach der Streichung nicht neu simuliert.

[Korrelationen](dependence175.csv) · [Zusatztest](stress175.csv). Die Spalten trades_a und trades_b zählen einzelne Verkäufe einschließlich Teilverkäufen. Inaktive Kalenderwochen erhalten für die Gesamtkorrelation null. Die kleine Zahl gemeinsamer Wochen begrenzt die Aussagekraft.

## M19.175 · Vergleich bei 1.000 USDT Gesamtkapital

29.01.2024 bis einschließlich 20.12.2026, 14 Basispunkte je Seite einschließlich modellierter Slippage, Funding zusätzlich. USDT nach Kosten. Der Drawdown basiert auf realisierten Verkäufen. Offene Verluste können höher liegen.

| Konto | Positionen | Netto | Ohne eigene Top 5 | Ohne ALGO-Top 5 | Drawdown |
|---|---:|---:|---:|---:|---:|
| M19.153 | 78 | 767,67 | 118,44 | 118,44 | 8,49 % |
| Long | 149 | 1.300,90 | −218,09 | 1.326,39 | 19,52 % |
| Short | 126 | −334,66 | −724,08 | −429,41 | 40,76 % |
| ALGO / Reserve 50/50 | 78 | 385,04 | 60,41 | 60,41 | 4,55 % |
| ALGO / Long 50/50 | 227 | 1.037,16 | 298,92 | 725,13 | 13,45 % |
| ALGO / Short 50/50 | 204 | 227,71 | −185,36 | −154,99 | 18,59 % |
| ALGO / Long / Short 50/25/25 | 353 | 639,51 | 178,57 | 289,16 | 7,26 % |

Beim separaten Neustart 2026 lag ALGO bei +127,40 USDT, Long bei −108,44 und Short bei −164,60. ALGO / Long erzielte +12,13 und das Dreierkonto −4,37. Die Long-Komponente verdiente vor allem 2024 mit +1.257,63 USDT im separaten Jahreslauf. Die Teilperioden starten jeweils neu und enthalten nur vollständig abgeschlossene Positionen.

Im Dreierkonto entfielen insgesamt +386,58 auf ALGO, +323,95 auf Long und −71,02 USDT auf Short. Das Dreierkonto besteht drei der sechs Prüfungen, die beiden Zweierkonten keine. Der reine Long-Zusatz scheitert unter anderem am höheren Drawdown. Unabhängige Signalregeln allein garantieren keine stabilen Erträge.

## Reproduktion und Grenzen

Die Konten verwenden höchstens das verfügbare Kapital bis 1.000 USDT mit Gebührenreserve. Ein Platz je Strategie, Verkauf vor Neukauf. Bei Symbolkonflikten erhält der Long Vorrang. Die feste Gewichtung begrenzt den Nominalbetrag bei Einstieg. ALGO nutzt dieselbe Losgröße, Teilverkaufslogik und Ausführungsverzögerung wie M19.153. Die beiden neuen Komponenten verwenden fraktionale Mengen. Bei allen zehn ALGO-Kontrollen stimmen Positionszahl, Netto, Drawdown und Wochenrest mit M19.155 überein.

Für die Übernahme gelten je Gesamtzeitraum, 2024–25 und 2026 bei 7 und 14 Basispunkten die Kriterien aus M19.170 gegen M19.153. Positives Netto von mindestens 90 % der Kontrolle, kein höherer Drawdown, positiver Rest ohne eigene und ohne Kontroll-Top-5 sowie besserer eigener Rest. Die Historie wurde bereits untersucht. Die Regeln wurden vor der Auswertung festgelegt. Kein Zugriff auf 2027, keine Betriebsänderung. Die tatsächliche Ausführungsqualität bleibt offen.

Aus scripts/m19100 mit den eingefrorenen Daten unter /tmp ausführen. Für die optionale Gegenprobe ref175.py aus [Claude-Auftrag #2743](https://github.com/Achi1984/meridian/issues/2743) auf PYTHONPATH legen. Beide Richtungen stimmten an allen 1.056 Entscheidungstagen überein. Das prüft die Auswahl auf identischen Eingaben.

```sh
python study175.py /tmp
python -m unittest test_*13[05].py test_*14[05].py test_*15[05].py test_*16[05].py test_*17[05].py
python cross175.py /tmp
```
