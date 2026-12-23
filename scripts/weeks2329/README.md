# Wo Meridian verdient und wie viel davon wiederholbar ist

[Vorabplan #2329](https://github.com/Achi1984/meridian/issues/2329) · [Claude #2331](https://github.com/Achi1984/meridian/pull/2331) · Dezember 2021 bis November 2026. Forschung auf bekannten Simulationen. Keine neue Handelsregel. 2027 bleibt gesperrt.

## Montag bis Samstag mit voller ETH-Gegenposition

69 von 93 Wochen aus #2328. 5 Long- und 19 Short-Wochen ohne vollständige Risikohistorie fehlen. 119 Altcoin-Positionen, davon 10 mit 30–59 und 3 mit 60–89 Tagen, eine unklar, 105 mindestens 90 Tage. Keine unter 30 Tagen. Deshalb separate Listingstudie. Je Richtung und Block 1.000 USDT, Zielrisiko höchstens 10 USDT, kein Zinseszins. Summen über zwei getrennte Blöcke sind keine Kontorenditen.

| Auswahl | aktive Wochen | Netto USDT | Top 5 am positiven PnL | ohne Top 5 | doppelte Kosten ohne Top 5 |
|---|---:|---:|---:|---:|---:|
| Long |25|104,47|72,7 %|3,65|−4,39|
| Long Momentum |16|68,40|92,1 %|−8,43|−11,03|
| Short |44|78,68|36,7 %|21,78|3,16|
| Short Momentum |25|61,59|57,2 %|10,74|3,09|
| Short Ausbruch |9|10,48|100 %|−8,39|−10,30|

Trendfilter auf denselben Signalterminen, ohne Umverteilung freier Mittel. Sonntags-Open gegen 60 Tage zuvor oder jenseits der 20 vorherigen Tages-Opens in Handelsrichtung. Fehlende Historie bleibt Cash. Kein Long-Ausbruch. Kein unabhängiger CTA-Index. Schiefe aktiver Wochen Long +1,11, Short −0,34, Momentum +1,50 bzw. +0,27. Ohne fünf beste Einzelpositionen samt proportionalem Hedge bleiben +11,54 und +27,42. Bei Konzentration zählt auch die Zahl der Gewinnwochen (15 bzw. 27).

Die besten fünf Long-Wochen verdienen 117,48 mit Altcoins und verlieren 16,65 mit ETH. In den zehn Verlustwochen liefern Altcoins zusammen +24,32, ETH −58,52. Short dagegen verliert in 17 Verlustwochen 84,38 auf den Altcoins, ETH gleicht 7,93 aus. Keine kausale Aussage zu einem Weglassen des Hedges.

| Median vor Einstieg | Long Top 5 / Verluste | Short Top 5 / Verluste |
|---|---:|---:|
| BTC 30 Tage in % | −11,95 / −1,40 | +14,66 / +6,24 |
| Altcoin-Veränderung 7 Tage in % | −12,62 / −6,02 | −11,85 / −9,70 |
| Tagesumsatz Mio. USDT | 198 / 361 | 224 / 213 |
| Amihud in bp pro Mio. | 2,81 / 1,44 | 1,56 / 1,78 |
| OI-Veränderung in % | −3,00 / −0,59 | +0,63 / −1,20 |
| Letztes Funding in bp | +1,00 / +0,17 | −0,31 / +0,49 |

Pro Woche Median der Positionen. Umsatz, absolute Tagesbewegung geteilt durch Umsatz und Kursveränderung D−8 bis D−2. OI in Kontrakten D−3 bis D−2 jeweils 23:45 UTC. Funding letzter Satz vor Einstieg, unterschiedliche Intervalle. 119/119 abgedeckt. Amihud ist ein indirektes Liquiditätsmaß. BTC nach #2328, über +5 % steigend, unter −5 % fallend. Auch Nominalgrößen unterscheiden sich. Die Auswahl der Extremwochen ist rückblickend.

Zirkulärer Bootstrap mit 10.000 Ziehungen, 4 Kalenderwochen, Seed 2329. Keine Signale zählen als null, bekannte Datenlücken bleiben fehlend. 95%-Intervall USDT je Kalenderwoche zusammen Long [0,045; 0,838], Short [0,015; 0,647]. In allen vier Einzelblöcken ist null enthalten. Doppelter Kostenstress ohne fünf beste Wochen 2021–23 und 2024–26 Long −17,30 / −15,86, Short −21,26 / −10,01. Damit scheitert die Robustheitsregel. Claude bestätigt die Top-5-Anteile und das Vorzeichen der gepoolten Grenzen mit eigenem Zufallsgenerator. Keine Korrektur für frühere Strategiewahl, keine unabhängige Bestätigung.

## Listingstudie

567 Binance USD-M Symbole nach Ausschlüssen aus #2307. Alter ab erstem archiviertem Handelstag mit Umsatz, nicht globales Tokenalter oder genaue Uhrzeit. Linkszensierte Serien und bekannte frühere Archivlücken ausgeschlossen. Einstieg am UTC-Tages-Open nach genau 7/14/30/60/90 Kalendertagen, Ausstieg fünf Tage später, durchgängige Tagesreihe erforderlich. 2.728 von 2.805 Fällen mit auswertbaren Kursen und Funding. Funding zu Markkursen nach Einstieg bis einschließlich Ausstieg, eindeutig anschließende Intervalle verlangt. 10 bzw. 20 bp je Seite auf Ein- und Ausstiegswert. Kein ETH-Hedge. Je 100 USDT Nominal als lineare Rechengröße, ohne Margin, Stopps oder Liquidation. Verluste über 100 % illustrieren den nicht finanzierbaren Pfad. Keine simulierte Kontorendite.

| Tag | n | Long Ø % | Short Ø % | Short schlechtester Fall % | Short Stress USDT |
|---|---:|---:|---:|---:|---:|
|7|546|−0,46|0,06|−846,22|−928,49|
|14|549|−0,95|0,55|−446,59|−445,75|
|30|549|−1,11|0,72|−270,08|−485,30|
|60|550|−1,60|1,21|−175,43|−32,20|
|90|534|0,38|−0,78|−151,88|−953,26|

Ergänzender Stress summiert nach Einstiegswoche bei doppelten Kosten ohne die fünf besten Wochen. Alle zehn gepoolten Intervalle umfassen null. Termine desselben Coins und zeitgleiche Einstiege sind abhängig. Teilweise belegte Wochen enthalten nur verfügbare Fälle. Fehlende Ausstiege, Delistings und wechselnde Kontrakte können verzerren.

Tag 60 Short bei fallendem BTC +3,56 % (162), seitwärts −0,93 % (189), steigend +1,32 % (199). Gewinner gegenüber Verlierern im Median 20,16 gegenüber 14,44 Mio. Tagesumsatz und rund 91.758 gegenüber 71.358 USDT Tiefe. OI −0,61 gegenüber −0,77 %, Funding jeweils 0,5 bp. Umsatz und Amihud hier D−6 bis D−2, OI Vortag 00:00 bis 23:45, Tiefe kleinere Buchseite bei ±1 % am letzten gemeinsamen Vortagssnapshot. Tiefe bei 522/550 vorhanden. Keine nachträgliche Filteroptimierung.

## Reproduktion

Python 3.11+, numpy 2.3.5, pandas 2.2.3. Im Forschungsordner genügt python check.py für die archivierten Summen. Für den vollständigen Lauf in einer Arbeitskopie ergänzen:

- scripts/risk2327 aus #2328 bei 0794eb0f40287bbc784bb7f3b24f53dc4ffd3e06 direkt ins Arbeitsverzeichnis kopieren, außerdem select30.py und noncrypto.txt aus scripts/shorts #2307 bei 53e8907b4b7115fbe82e107f34cbbb7c4f6b04a1.
- days*.csv aus Actions 51344183535, legs*.gz aus 51366966348, extra*.jsonl aus 51430150730. Mit sha256sum -c daily.sha256 sowie legs.sha256 und extra.sha256 prüfen. Artefakte laufen ab. Neue Erhebung über collect2329.py mit Index 0 bis 7 kann abweichen.
- python -m unittest test2329 test_risk, python study2329.py und python eventstress.py. Ohne Roharchive lassen sich die Ereignisse über cat events.csv.0? > events2329.csv wiederherstellen. Optional compare2329.py mit scripts/concentration_audit aus #2331 im Importpfad.

summary2329 und profile2329 zeigen Wochen, trades2329 die Komponenten, netpanel2329 die Listingblöcke und BTC-Phasen, factors2329 die Merkmale und Abdeckung, stress2329 die Wochenstresstests. trimmed im Netto-Panel entfernt einzelne Trades, stress entfernt ganze Wochen.
