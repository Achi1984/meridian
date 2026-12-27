# M23.101–150 · Teilverkauf oder Platz freigeben?

**24 Stunden bleiben Referenz.** Keine neue Variante erfüllt [#3020](https://github.com/Achi1984/meridian/issues/3020). Historische Forschung bis November 2026 ohne Anpassung der Regeln, Betriebszugriff oder Aktivierung. 2027 bleibt gesperrt.

## 101–110 · Feste Aufteilung

Bei positivem Netto nach 24 Stunden werden 50 % am nächsten Viertelstundenbeginn verkauft, die übrigen 50 % nach 72 Stunden. Bei Netto ≤ 0 erfolgt der vollständige Verkauf nach 24 h 15 min. Eine Teilposition belegt weiterhin den Platz und das Symbol. 1.000 USDT Startkapital, 100 je Einstieg, kein Hebel, 7 oder 14 Basispunkte je Seite plus Funding proportional zur offenen Menge. Keine gesonderte Mindestgebühr oder zusätzliche Marktbewegung durch eigene Orders modelliert.

OKX ab 29. Januar 2024, drei Plätze inklusive ALGO. Gewinne in USDT. Rückgänge und Stresstests bei 7 Basispunkten.

| Verkauf | Netto | Doppelte Kosten | Max. Rückgang | Ohne beste 5 Trades | Ohne beste 5 Wochen |
|---|---:|---:|---:|---:|---:|
| 24 h | 280,85 | 245,77 | 3,82 % | 181,01 | 126,46 |
| 24 h 15 min | 244,25 | 215,22 | 2,87 % | 139,39 | 89,22 |
| 50/50 | 295,71 | 268,26 | 3,03 % | 156,87 | 117,61 |
| Gewinner bis 72 h | 394,01 | 366,43 | 4,22 % | 178,99 | 139,59 |

Der verzögerte Kontrollverkauf verändert auch die Auswahl der Folgegeschäfte. 50/50 und 72 h nutzen dieselben 194 Einstiege. Bei nur einem Rotationsplatz ergeben sich 174,20 USDT mit Teilverkauf gegenüber 202,57 nach 24 h und 286,58 mit vollständiger Verlängerung. Der Unterschied zwischen den Konten enthält sowohl ALGO als auch die höhere Platzzahl.

## 111–120 · Halten gegen Neueinstieg

Bei einem Platz entfallen 75 von 175 OKX-Signalen. 19 treffen ausschließlich auf die Wartezeit bis zur Ausführung. Von den übrigen 56 betreffen 29 denselben Coin. Bei gleicher Marktexposition kostet der erneute Kauf dort lediglich zusätzliche Gebühren. Bei den 27 anderen Coins liegt das Halten der halben Position 17-mal vorn, im Mittel um 1,21 USDT und im Median um 0,11. Im früheren Binance-Zeitraum 2022–23 sind es 9 von 17 mit einem Mittelwert von −0,23. Daraus folgt keine allgemeine Wechselregel.

[Vergleiche](contests.csv) ab dem nächsten Open bis 24 h nach Konflikt. Die Altposition wird gegenüber sofortiger Liquidation bewertet, bei früherem Ablauf bleibt Cash. Der Konkurrent startet mit gleichem aktuellem Nominalwert (new_equal) oder 100 USDT (new100). Die Auswertung trennt Wartezeit, Verlängerung und Symbolgleichheit. Überschneidende Konflikte sind keine unabhängigen Trades. Die Differenzen fließen nicht in die Konten ein.

## 121–130 · Konzentration

Nach [Einstiegsjahr und BTC-Vortag](groups.csv) beträgt der Vorteil von 50/50 auf OKX 2024 +26,16 USDT, 2025 −25,87 und 2026 bis November +14,57. Nach schwachem oder flachem BTC-Tag beträgt die Differenz insgesamt +13,73, nach positivem +1,13. Grundlage sind die beiden letzten abgeschlossenen BTCUSDT-Spot-Tage vor 00:15 UTC. ALGO ist separat ausgewiesen. Diese Aufteilung beschreibt die Stichprobe und steuert keine Auswahl.

## 131–150 · Gemeinsame Bewertung

[Konten](accounts.csv) enthalten offene Nettowerte inklusive möglicher Ausstiegsgebühr im 15-Minuten-Raster. Zwischenzeitliche Extrema bleiben unbekannt. ALGO-Verkäufe zwischen zwei Punkten gehen am nächsten Rasterpunkt mit tatsächlichem Erlös ein. Bei fehlendem Kurs entfällt der gesamte Zeitpunkt (holes). Bei drei Plätzen fehlt auf OKX kein Zeitpunkt, früh einer und auf Binance später je nach Lauf bis zu vier. Konten mit ALGO sind gemeinsame Modelle ohne Börsentransfers. reprice verwendet OKX-Signale auf Binance, Binance die dortigen eigenen Signale. Diese Reihen sind abhängig.

Verkauf vor Kauf, Rotation vor ALGO, maximal eine Position je Symbol. Gleiche feste ALGO-Laufzeiten wie #3019. Teilverkäufe zählen als ein Trade, realisierte Tranchen nach tatsächlicher Verkaufswoche. Das 99-%-Intervall für den Wochenunterschied zu 24 h nach ursprünglicher Verkaufswoche enthält bei 50/50 auf OKX mit drei Plätzen null (−0,84 bis +0,99 USDT). 10.000 zyklische Stichproben mit Vierwochenblöcken inklusive Nullwochen, Seed 2351. Auch ohne die fünf besten Trades oder Verkaufswochen muss das Netto in jeder Reihe positiv bleiben. Keine Freigabe aus Entwicklungsdaten.

## Reproduktion

Wie in #3019 OLD, INPUT und DATA als absolute Pfade exportieren. Zusätzlich benötigt m20next/prices.py die verifizierten BTC-Archive unter btc200, m19205 und m193/cache. Python ab 3.10 mit NumPy und pandas. Im Modulordner ausführen.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```

[Claude #3021](https://github.com/Achi1984/meridian/issues/3021) prüft 1.342 Teilverkaufsverläufe, [Copilot #3023](https://github.com/Achi1984/meridian/pull/3023) die Rückgänge der 64 übergebenen Kontokurven. Die Kontenbildung erfolgt im Hauptprogramm. 32 Nettosummen werden gegen #3019 geprüft.
