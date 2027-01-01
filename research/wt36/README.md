# WT36 · Ausbruch mit BTC-Bestätigung

[#3715](https://github.com/Achi1984/meridian/issues/3715) · Reine Forschung. Keine Orders oder Änderungen am Betrieb.

## Was aus 150 USDT wurde

Cubrik OHLCV in USDT vom 02.10. bis einschließlich 30.12.2026 UTC. 90 Tage, 201 durchgehende Trades, 90 positive Abschlüsse inklusive einer positiven Schlussbewertung. Zusätzlich 60 getrennte 36h-Blöcke mit je 150 USDT, insgesamt 216 Trades, maximal sieben je Block. Beide Rechnungen nutzen dieselben Kerzen.

| Modell | Durchgehend | Positive Blöcke | Median | Bester Block |
|---|---:|---:|---:|---:|
| 25× auf 80 % Margin, brutto | 4,91 | 29 | 146,62 | 796,32 |
| Wie oben nach Modellkosten | 0,01 | 23 | 133,06 | 719,45 |
| 1 % Stopprisiko vor Kosten, nach Modellkosten | 178,07 | 33 | 150,37 | 160,06 |

Kein Block erreichte 4.560. Die aggressive Rechnung ignoriert Mindestgrößen und Liquidation. Der Restbetrag ist rein mathematisch. Die Kontrolle verlor maximal 18,63 % zwischen abgeschlossenen Trades. Intratrade kann der Rückgang größer sein. Pro Seite 5 bp Gebühr plus 2 bp Slippage auf den jeweiligen Umsatz, keine Fundingdaten. Cubrik bestätigt im Kerzenabruf keinen Perpetual-Kontrakt. Der Futures-Jahresvergleich steht aus.

Bei unveränderter Tradeauswahl isoliert gerechnet endeten 119 Shorts mit 211,07 und 82 Longs mit 126,55 USDT im Kontrollmodell. Nach Einstiegsmonat isoliert ergaben Oktober 146,63, November 172,79 und Dezember 158,13 USDT. Das sind nachträgliche Diagnosen, keine getestete Short-only-Strategie. Zwei Größenmodelle, kein Parameterscan, kein unabhängiger Nachweis. Nächster Prüfpunkt ist der Richtungsvergleich auf separaten Futures-Daten mit Funding.

## Annahmen

Das Beispiel nennt 15m-Schlussausbruch, 2,5-faches Volumen, Bitcoin-Bestätigung, Stop 1,5 %, Ziel 2,5 %, 25× Hebel und Reinvestition. Die Definitionen der Kursmarken, BTC-Richtung, Einsatzquote und KI-Auswahl fehlen. Bei vollständigen Ziel- und Stopausstiegen wären für die neun Gewinner ca. 75–85 % und für die zwei Verlierer ca. 26–31 % Margin nötig. Bei festen 80 % ergeben neun Gewinne und zwei Verluste 150 × 1,5⁹ × 0,7² = 2.825,59 USDT brutto.

Ersatzregeln gemäß Issue vor dem Test. Schluss außerhalb der 20 vorherigen Hochs/Tiefs, Volumen mindestens 2,5× Mittel der beiden vorigen Kerzen, BTC-Schlussänderung über vier Kerzen mit gleichem Vorzeichen. Höchstes Volumenverhältnis, danach alphabetisch. Nächstes Open, eine Position, Gaps durch Stop zum Open, bei Konflikt ab Open Stop zuerst. Offene Positionen am Testende zum Schluss bewertet. Exakte Bruchteile. Keine diskretionäre KI, kein Orderbuch.

## Reproduktion

Cubrik get_candles je BTC/USDT, HYPE/USDT, SUI/USDT, SOL/USDT mit timeframe 15m, limit 500, end ab 2026-12-31 in fünf Tagesschritten zurück bis 2026-10-02 (19 Abrufe je Markt). Jeweils das candles-Array als data/SYMBOLindex.json speichern, etwa data/SOL0.json. Python 3.10+ im Ordner ausführen.

    python -m unittest -v test_wt36
    python wt36.py data

results.txt enthält die SHA-256-Werte der verwendeten normalisierten Reihen inklusive 21 Vorlaufkerzen. trades.csv enthält Lauf 0 durchgehend und Lauf 1 bis 60 mit Neustart. Zeiten bezeichnen Kerzenanfänge UTC. Die Ausstiegsminute innerhalb der Kerze ist unbekannt. Die Quelldaten werden nicht weiterverteilt.
