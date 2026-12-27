# M20.31–40 · Offline-Diagnosen

Im Modulordner mit Python 3.11 und IANA-Zeitzonen ausführen. `python -m unittest test_signals` prüft neun Fälle. Zeitstempel müssen eine Zeitzone haben und vor dem 1. Dezember 2026 UTC liegen. Keine Freigabe und kein Netzwerkzugriff.

## Historische Referenz

M20.31 übernimmt die Ergebnistabelle aus [#2924](https://github.com/Achi1984/meridian/blob/6679f87e183185b6bd67ef3d7422f4434e36bef9/research/gb26_35/score_trio.csv) als gb_original.csv mit Prüfsumme. Die elf Reihen für BCH, OP und ONDO von Februar 2024 bis November 2026 liegen alle im Minus. GB26 verlor 15,22 bp je Trade bei 7.295 Trades, GB27 8,80 bp bei 3.736 und GB28 13,83 bp bei 5.125. Das sind die übernommenen Originalkosten gemäß #2918 einschließlich Sonderfall GB32. Die Tabelle prüft keine Rohdaten. Kein erneutes Optimieren. GB26 ist als Warnindikator interessant, denn laut Originalbericht folgte innerhalb von 15 Minuten in 27,14 % statt 18,18 % der Vergleichsminuten ein Ausbruch. Überlappende Warnungen und die nachträgliche Vergleichsgruppe begrenzen die Aussagekraft.

## Feste Diagnosen für die nächste Auswertung

- 32 berechnet die Abdeckung von OS01 und OS02 nach #2540 getrennt. Normalisierte Binance-5m-Werte mit Empfangszeit je Kandidat, höchstens 90 Sekunden alt. Lücken als eigene Zeilen. Der Betrieb des Sammlers ist mit #2541 und #2606 allein nicht belegt.
- 33/34 prüfen GB26, GB27 und GB28 nach #2918. Alte Spanne ohne Signalkerze. GB27 erst fünf Minuten später, GB28 nur bei Basissignal. Eingaben aus abgeschlossenen Kerzen.
- 35 vergleicht Minutenrenditen in beiden Richtungen durch Vertauschen der Reihen. Minuten 1, 5, 15, 30, 60 innerhalb derselben Handelssitzung. Keine Lückenfüllung oder Auswahl des besten Horizonts.
- 36 misst Kryptorendite Freitag 16 Uhr bis Montag 09:30 New York und anschließende Aktienrendite zu denselben fünf Horizonten. Nur bestätigte reguläre Sitzungen einspeisen. Feiertage und Futures-Wiedereröffnung bleiben separat.
- 37 wählt je Indikator nur bereits empfangene Veröffentlichungen. 38 markiert steigenden Kurs und steigendes Open Interest bei negativem Funding und positiven Short-Liquidationen als zu prüfende Kombination. Identische vorab festgelegte 5-Minuten-Fenster und zeitgleich bekanntes Funding vorausgesetzt.
- 39 vergleicht je Handelsplatz identische Bruttorenditen abzüglich beidseitiger Gebühren, halber Spanne und Slippage. Funding separat mit Vorzeichen. 40 setzt alternativ pauschal 7/14 bp je Seite an. Eingabe als Dezimalrenditen je konstantem Nominal. Additive Ergebnisse getrennt für 2022–23 und 2024–November 2026. Abzug der fünf besten Abschlüsse oder aktiven ISO-Verkaufswochen nur bei mehr als fünf Beobachtungen. Keine Portfoliorendite.

Für 32–40 sind dies Funktionsprüfungen. Für empirische Aussagen fehlen eingebundene, zeitlich abgeglichene Einzelbeobachtungen mit Herkunftsnachweis. Der Aufrufer muss Verfügbarkeit, korrekte Sitzung und Instrumentenzuordnung prüfen. Weder statistische Signifikanz noch Handelbarkeit sind belegt.
