# Welche Meridian-Strategie passt zu welchem Markt?

Stand 22.12.2026 · [Auftrag #2256](https://github.com/Achi1984/meridian/issues/2256) · [Marktvergleich][gruppen] · [V12-Sichtung][v12]

**Für die weitere Beobachtung hat die langsame Trendfolge MT im Gesamtportfolio die stärksten Belege.** In beiden historischen Abschnitten erfüllte sie die vorab festgelegten Kriterien. Aktien-ETFs und Krypto trugen in beiden Abschnitten positiv bei. Wie profitabel jede Gruppe nach ihren eigenen Kosten wäre, bleibt offen. Der schnelle Donchian-Ausbruch D2 bestand auf keinem der sieben zusätzlich geprüften Märkte.

Diese Übersicht ordnet vorhandene Tests ein und ergänzt den historischen Aktienvergleich. Sie erteilt keine Freigabe und ändert weder Konten noch Testregeln. Historische Abschnitte haben unterschiedliche Längen. Sie sind keine systematische Einteilung in Bullen-, Bären- oder Seitwärtsmärkte.

## 1 · Dieselbe langsame Trendfolge über neun Märkte

[MT][mt] kombiniert Trends über 90, 180 und 365 Tage und begrenzt das Gewicht nach Volatilität. Die Tabelle zeigt den **Bruttobeitrag zum Portfolio in Prozentpunkten**, jeweils als Summe der gerundeten Tagesbeiträge. Handelskosten gehen erst in die Portfoliorechnung ein. Eine eigene Nettorendite oder ein eigener maximaler Rückgang je Markt lässt sich daraus nicht ableiten.

| Markt | Juni 2015 bis Juni 2023 | Juni 2023 bis November 2026 | Aussage und Grenze |
|---|---:|---:|---|
| BTC, ETH, SOL | +25,9 | +6,1 | BTC und SOL in beiden Abschnitten positiv. ETH im zweiten bei −2,0. SOL erst ab 2020. |
| Gold | +1,3 | +9,3 | Positiv in beiden Abschnitten. Der größere Beitrag stammt aus der jüngeren Phase. |
| Silber | −4,8 | +3,9 | Wechsel ins Plus. Eine gemeinsame Bewertung mit Gold verdeckt den früheren Verlust. |
| WTI-Öl | +9,7 | −2,3 | Allein der 20.04.2020 brachte +5,55 Punkte. Den Einfluss des negativen Ölpreises und der Kontraktwechsel prüfen. |
| US-Aktien-ETFs SPY und QQQ | +9,7 | +10,4 | Beide Fonds trugen jeweils positiv bei. Eine Übertragung auf einzelne Aktien ist offen. |
| Südkorea-ETF EWY | +9,0 | +1,8 | Positiver Beitrag in beiden Abschnitten. EWY fehlt in der cubrik-Demo. |

**Gesamtportfolio nach modellierten Handelskosten** · [Ergebnis und Kostenstress][mt] · [Berechnung][code]

| Zeitraum | Rendite | Rendite pro Jahr | Max. Rückgang | Sharpe |
|---|---:|---:|---:|---:|
| Erster Abschnitt | +50,5 % | +5,2 % | 14,4 % | 0,65 |
| Zweiter Abschnitt | +28,4 % | +7,5 % | 10,0 % | 0,83 |
| Gesamtlauf mit doppelten Handelskosten | +75,0 % | +5,0 % | 16,6 % | 0,61 |

Der Ansatz von 12 Basispunkten je umgeschichtetem Nominalwert erfasst weder Funding noch Finanzierung. Endloskurse von Futures können bei Kontraktwechseln springen. Der Gesamtlauf mit doppelten Kosten ist eine eigene Rechnung. Keine Zeilen addieren oder Marktbeiträge mit Kontorenditen vergleichen.

## 2 · Was beim Übertragen der Regeln passiert

| Markt und Regel | Historischer Befund nach modellierten Kosten | Konsequenz für die Forschung |
|---|---|---|
| Krypto · [D2 auf zehn weiteren Coins][d2k] | Nur UNI bestand. Im jüngeren Abschnitt lag der gleichgewichtete Korb der zehn Coins bei −1,86 %. | Keine breite Übertragung. UNI wäre nachträglich ausgewählt. |
| Gold · [Aurum, MACD auf Stundenbasis][gold] | XAU Oktober 2025 bis Dezember 2026 +20,5 %. Vier benachbarte Einstellungen +6,8 bis +14,5 %. Früherer PAXG-Test 2021–2025 bei 205 Trades −13,8 %, selbst ohne Kosten −6,0 %. | Kurzfristig robust gegenüber Parameteränderungen. Gold-Hausse, Volatilität, Handelszeiten und Instrument wechselten. Die Ursache bleibt offen. |
| Gold und Silber · [D2][d2] | Gold −9,6 % / +1,5 %, Silber −4,7 % / −4,7 %. Bei doppelten Kosten über den Gesamttest −18,3 % bzw. −17,3 %. | Keiner der beiden Märkte bestand. |
| Öl · [D2][d2] | WTI +16,5 % / −9,5 %, Brent +14,0 % / −4,7 %. | Beide kippten nach der Zeitteilung im Juni 2022 ins Minus. |
| Aktien-ETFs · [D2][d2] | SPY −18,6 % / −7,3 %, QQQ −5,4 % / −3,3 %, EWY −19,0 % / +8,1 %. | Auch EWY verfehlte die Kriterien über beide Abschnitte. |
| US-Indizes · [Gegenbewegung][index] | SPX500 und NAS100 auf Stundenbasis jeweils +0,9 % vor Kosten. Nach Kosten −1,1 % und −0,8 %, bei doppelten Kosten −3,1 % und −2,6 %. | Die Tagesregel lieferte nur sechs bzw. zwei Trades. Mindestzahl 25 verfehlt. |
| Devisen · [Aurum-Übertragung][fx] | EUR/USD −0,2 % aus elf Trades, GBP/USD −1,2 % aus zwölf. USD/JPY ohne Ausführung wegen Mindestgröße. | Zu wenig Beobachtungen. Bei EUR/USD verbessert sich das Ergebnis unter Kostenstress auf +0,5 %. Vor Interpretation Ausführungspfade abgleichen. |
| Einzelaktien, Branchen-ETFs und eigenständiges Aktien-Momentum | Historischer Signalvergleich in Abschnitt 5. | [Separater Prüfauftrag #2257](https://github.com/Achi1984/meridian/issues/2257). Eine Auswahl nach heute bekannten Gewinnern würde den Vergleich verzerren. |

Die [D2-Marktprüfung][d2plan] verwendet 12 Basispunkte je Seite, ohne Finanzierung und Funding. Die Wertepaare der drei D2-Zeilen zu Rohstoffen und Aktien beziehen sich auf Januar 2012 bis November 2026 mit Teilung im Juni 2022. Die [Aurum-Übertragung][fxplan] verwendet andere Annahmen für Spread, Kommission und Slippage. Die Quellen weisen für diese Einzelvergleiche keinen durchgängig vergleichbaren Drawdown aus.

## 3 · Wie stark die Ausführung den Kryptovergleich verändert

BTC, ETH und SOL, je 1.000 USDT Start. Die Jahre beginnen am 1. Dezember 2024 bzw. 2025 und umfassen je 365 Tage. Stress verdoppelt die modellierten Handelskosten. Der Ausschluss der drei größten Nettogewinner ist ein separater Test mit ursprünglichen Mengen. Ein Gedankenstrich bedeutet fehlenden Beleg.

| Regel | Netto älter / jünger in USDT | Jünger bei doppelten Kosten | Jünger ohne drei Gewinner | Max. Rückgang jünger |
|---|---:|---:|---:|---:|
| [V12.182 Maker mit Kostenfilter][delay] | −11,93 / +15,37 | +11,86 | +4,68 | — |
| [V12.185 Maker mit tieferem Durchhandel][deep] | — / +12,01 | +7,58 | +1,32 | — |
| [V12.197 gestaffelter Einstieg][scale] | −7,22 / −12,46 | −41,75 | −46,02 | 4,50 % |
| [Halten im V12.197-Vergleich][scale] | −68,98 / −108,00 | −108,32 | — | 14,04 % |

V12.182 fiel im jüngeren Jahr mit einer Minute Verzögerung auf −5,36 USDT. **V12.185 bleibt eine offene Prüffrage.** Für die 53 simulierten Ausführungen fehlen im vorliegenden Vergleich die entsprechende Verzögerungsprobe und das ältere Jahr. V12.197 verlor weniger als Halten, blieb aber netto negativ.

## 4 · Laufende Beobachtungen separat lesen

| Datenstand | Vorwärtsergebnis | Aussagegrenze |
|---|---|---|
| [MT-Tracker][mtforward] am 22.12.2026 | −1,15 % in sieben Tagen | Entscheidung am 16.06.2027. Die [cubrik-Demo][demo] hat andere Instrumente. |
| [ETF-Vergleich][etf] bis 21.12.2026 | Elf gemeinsame Handelstage, je 1.000 USD. Trend −3,38 USD bei 1,06 % Rückgang, Halten −10,89 USD bei 2,51 %. | Beide im Minus. SPY, GLD und SLV mischen Aktien und Edelmetalle. Das Modell berechnet 0,10 % je Kauf und Verkauf. |

Den [Aurum-Größenfehler](https://github.com/Achi1984/meridian/issues/2250) separat behandeln. Der betroffene Demo-Trade eignet sich nicht für die Bewertung der Regel.

## 5 · Einzelaktien, Branchen und Länder im historischen Vergleich

[Simulation](https://github.com/Achi1984/meridian/actions/runs/51112125200) · [Regeln vor dem Lauf](https://github.com/Achi1984/meridian/issues/2257#issuecomment-7959059984) · [Code](https://github.com/Achi1984/meridian/tree/1b055eaf70af29fcc807bb3e1e9dbee12d506972/scripts/equity_fit)

Je Instrument und Zeitraum 1.000 USD, vollständig in der Position oder unverzinst in bar. Spalten zeigen den Median je Gruppe. Netto, doppelte Kosten und Phasenbeiträge in USD, maximaler Rückgang auf Schlusskursbasis in Prozent. „Besser“ zählt Instrumente mit mehr Nettoertrag als Halten. Die letzten zwei Spalten zeigen Tagesbeiträge bei SPY am Vortag über seinem 200-Tage-Mittel bzw. darunter oder gleich. Mediane lassen sich nicht addieren.

Die drei Signale verwenden den Schlusskurs des Vortags und handeln zum nächsten Eröffnungskurs. Trend nach 20-Tage-Mittel, Momentum nach 30-Tage-Veränderung und 50-Tage-Mittel, Ausbruch nach 20/10-Schlusskurskanal. Momentum und Ausbruch haben feste Stopps bei drei bzw. zwei durchschnittlichen Tageshandelsspannen (ATR14). Die Positionsgröße ist für alle Regeln vereinheitlicht.

Vier Einzelaktien (AAPL, AXP, BA, CAT), neun Branchenfonds (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY), drei Länderfonds (EWG, EWJ, EWY) und SPY. Die Länderfonds bilden die Märkte in USD näherungsweise ab. Die Auswahl ist klein und rückblickend festgelegt. Kein vollständiges historisches Aktienuniversum. Keine Übertragung auf alle Aktien.

Yahoo-Tageskurse mit Anpassungen, 10 bzw. 20 Basispunkte je Seite inklusive modellierter Slippage. Bruchstücke erlaubt, keine Steuern oder zusätzlichen Zinsen. Alle 17 Zeitreihen wurden mit dem NYSE-Kalender abgeglichen. Der Lauf protokolliert minimale Rundungsdifferenzen bei Tagesextremen und schließt Eröffnung und Schluss in die Spanne ein.

### 2018–2021

| Gruppe | Regel | Netto | Doppelt | Rückgang % | Besser | Über SMA | Sonst |
|---|---|---:|---:|---:|---:|---:|---:|
| Aktien | Halten | 588,26 | 585,08 | 46,50 | – | 459,83 | 128,43 |
| Aktien | Trend | -73,91 | -189,25 | 33,42 | 0/4 | -56,95 | -7,98 |
| Aktien | Momentum | -35,65 | -114,06 | 37,61 | 0/4 | 29,77 | 69,27 |
| Aktien | Ausbruch | 53,54 | 5,39 | 27,70 | 1/4 | 40,08 | 53,45 |
| Branchen | Halten | 545,66 | 542,57 | 36,07 | – | 450,03 | 99,10 |
| Branchen | Trend | 302,10 | 161,81 | 15,42 | 1/9 | 205,31 | 67,14 |
| Branchen | Momentum | 193,50 | 99,54 | 23,27 | 1/9 | 123,60 | 32,72 |
| Branchen | Ausbruch | 103,55 | 43,45 | 12,99 | 1/9 | 140,59 | 2,82 |
| Länder | Halten | 95,24 | 93,05 | 46,80 | – | 34,93 | 105,94 |
| Länder | Trend | -93,90 | -204,36 | 30,55 | 0/3 | -92,05 | -1,86 |
| Länder | Momentum | 22,41 | -52,42 | 26,58 | 0/3 | -39,20 | 60,37 |
| Länder | Ausbruch | 99,92 | 44,19 | 12,84 | 1/3 | 14,68 | 74,94 |
| SPY | Halten | 896,79 | 893,00 | 33,72 | – | 727,86 | 168,93 |
| SPY | Trend | 387,61 | 273,26 | 13,02 | 0/1 | 315,46 | 72,15 |
| SPY | Momentum | 331,56 | 254,01 | 13,19 | 0/1 | 266,97 | 64,59 |
| SPY | Ausbruch | 324,45 | 254,83 | 8,83 | 0/1 | 262,95 | 61,50 |
### 2022–2025

| Gruppe | Regel | Netto | Doppelt | Rückgang % | Besser | Über SMA | Sonst |
|---|---|---:|---:|---:|---:|---:|---:|
| Aktien | Halten | 958,76 | 954,85 | 33,70 | – | 923,36 | 216,78 |
| Aktien | Trend | 242,85 | 131,82 | 28,28 | 0/4 | 430,03 | 88,11 |
| Aktien | Momentum | 363,05 | 282,75 | 31,12 | 1/4 | 335,77 | -9,84 |
| Aktien | Ausbruch | 333,34 | 272,38 | 19,45 | 1/4 | 324,98 | 164,20 |
| Branchen | Halten | 345,11 | 342,42 | 25,26 | – | 219,32 | 112,63 |
| Branchen | Trend | 3,55 | -99,19 | 20,54 | 0/9 | 42,18 | -18,07 |
| Branchen | Momentum | 6,70 | -74,41 | 21,11 | 0/9 | 57,17 | -37,79 |
| Branchen | Ausbruch | 206,65 | 145,51 | 14,88 | 1/9 | 79,13 | 62,74 |
| Länder | Halten | 351,24 | 348,54 | 39,97 | – | 322,26 | 56,38 |
| Länder | Trend | 223,23 | 84,91 | 23,26 | 1/3 | 7,69 | 138,97 |
| Länder | Momentum | 36,57 | -45,04 | 20,30 | 0/3 | 9,09 | 92,33 |
| Länder | Ausbruch | 174,21 | 119,17 | 23,19 | 0/3 | 16,71 | 157,49 |
| SPY | Halten | 510,53 | 507,51 | 24,50 | – | 401,68 | 108,85 |
| SPY | Trend | 89,35 | -16,29 | 20,05 | 0/1 | 104,31 | -14,96 |
| SPY | Momentum | 109,92 | 22,54 | 16,91 | 0/1 | 172,57 | -62,65 |
| SPY | Ausbruch | 297,31 | 236,51 | 9,29 | 0/1 | 153,29 | 144,02 |

Die Phasen sind unterschiedlich lang. 2018–2021 lag SPY an 881 Handelstagen über dem Mittel und an 127 darunter oder gleich. 2022–2025 waren es 741 und 262. Die Beiträge messen keine Erträge pro Tag. Bei doppelten Kosten schlug der Ausbruch bei keinem Instrument in beiden Abschnitten das Halten.

[136 Ergebniszeilen](equity-2257.json) · SHA-256 der Eingabe im GitHub-Artefakt `c77d16c8c66b2c9d15b94e0473533e2ad00a9455c82483cf58f97933eba1437b`. Die Kursdatei ist nur befristet im Lauf verfügbar.

**Datenempfindlichkeit.** Im [Gegencheck](https://github.com/Achi1984/meridian/issues/942#issuecomment-7959323983) kippten drei sehr knappe SMA20-Signale zwischen zwei Kursabrufen (XLB, XLE, XLF). Der Branchenmedian für Trend 2018–2021 von 302,10 USD ist daher empfindlich. Die Anzahl der Vergleiche mit Vorsprung vor Halten blieb gleich.

**Einordnung.** Halten führt in sieben von acht Gruppenvergleichen beim Median des Nettoertrags. Nur bei den drei Länderfonds 2018–2021 lag der Ausbruch im Median knapp vor Halten. Bei doppelten Kosten drehte sich die Reihenfolge. Der Ausbruch reduziert den maximalen Rückgang bei SPY in beiden Zeiträumen deutlich. Die historischen Ergebnisse begründen keine Änderung am laufenden ETF-Vorwärtstest.

## 6 · Was eine belastbare Entscheidung noch braucht

1. Für jede Regel dieselben handelbaren Instrumente, Kalender, Risikobudgets und eine passende Haltealternative festlegen. Bei Aktien historische Indexmitglieder, ausgeschiedene Titel und Ausschüttungen einbeziehen.
2. Trend- und Volatilitätsphasen vorab definieren. Nur am Signalzeitpunkt verfügbare Daten nutzen. Kalenderabschnitte und Marktphasen getrennt berichten.
3. Nettoertrag, Rückgang, Handelszahl und Kosten je Markt dokumentieren. Fehlende Finanzierung, Funding, Leihgebühren und Rollkosten kennzeichnen. Ergebnisse mit identischen Mengen unter Kostenstress nachrechnen.
4. Eine neue unabhängige Prüfung vorab in [#2105](https://github.com/Achi1984/meridian/issues/2105) festhalten. Bereits ausgewertete Daten bleiben bekannte Historie.

[gruppen]: https://github.com/Achi1984/meridian/issues/2251#issuecomment-7958613913
[v12]: https://github.com/Achi1984/meridian/issues/2249#issuecomment-7958361488
[mt]: https://github.com/Achi1984/meridian/issues/2105#issuecomment-7812419017
[code]: https://github.com/Achi1984/meridian/blob/5255565d08a038fd6d535f65b42e13c0a274f123/scripts/backtest/mt_history.py
[d2k]: https://github.com/Achi1984/meridian/issues/2105#issuecomment-7749192650
[gold]: https://github.com/Achi1984/meridian/issues/2105#issuecomment-7727290202
[d2]: https://github.com/Achi1984/meridian/issues/2105#issuecomment-7750908306
[d2plan]: https://github.com/Achi1984/meridian/issues/2105#issuecomment-7750720270
[index]: https://github.com/Achi1984/meridian/issues/2105#issuecomment-7727224019
[fx]: https://github.com/Achi1984/meridian/issues/2105#issuecomment-7726460780
[fxplan]: https://github.com/Achi1984/meridian/issues/2105#issuecomment-7726444214
[delay]: https://github.com/Achi1984/meridian/issues/2243#issuecomment-7955884991
[deep]: https://github.com/Achi1984/meridian/issues/2241#issuecomment-7954947905
[scale]: https://github.com/Achi1984/meridian/issues/2247#issuecomment-7958061213
[mtforward]: https://github.com/Achi1984/meridian/blob/4798d720eaed722229047f54bf5fd6b6d49e37e0/meridian-forward-mt.json
[etf]: https://github.com/Achi1984/meridian/blob/4798d720eaed722229047f54bf5fd6b6d49e37e0/etf-forward-scorecard.md
[demo]: https://github.com/Achi1984/meridian/issues/2105#issuecomment-7813487003
