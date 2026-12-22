# Gemeinsamer historischer Vergleich

[Portfolioplan](https://github.com/Achi1984/meridian/issues/2271#issuecomment-7963510271) · [Faktorplan](https://github.com/Achi1984/meridian/issues/2272#issuecomment-7963495639) · [Portfolios](portfolios.csv) · [Marktpaare](factors.csv)

**Ergebnis.** Keine Variante erfüllt alle Anforderungen über beide Fenster. 2022–2025 hat dynamic_gold mit getrennten Verkäufen und Käufen das höchste Calmar-Verhältnis unter den synchronisierten Varianten, auch im Stress. 2019–2021 lag selbst diese Regel bei Netto und Calmar hinter beiden Kontrollen. Keine der 16 Richtungen im zweiten Versuch liefert ein positives durchschnittliches Netto im Folgetagsmodell. Keine Betriebsänderung.

## Portfolio lesen

- Je Fenster separat 10.000 USD. Alle kaufen zunächst BTC, ETH und QQQ zu gleichen Teilen abzüglich Kosten. Erst ab dem zweiten Monat gelten die individuellen Regeln. Die Werte sind deshalb nicht direkt mit den anders gestarteten Vorgängern vergleichbar.
- Hold behält die Stückzahlen. Monthly gleicht monatlich auf Drittel aus. Dynamic skaliert jedes Drittel mit der zugehörigen Stufe, Core hält je 20 % Kern als Ziel und steuert nur die übrigen 40 %. Cash, gold und mix leiten freies Gewicht in USD, GLD bzw. hälftig in beides. Die separate Referenz setzt ab dem zweiten Monat je 20 % für BTC, ETH, QQQ und GLD mal jeweilige Stufe an. Verbleibendes Geld liegt in USD.
- Zwei nicht überlappende Schlüsse unter 98 % oder über 102 % des SMA200 bewegen die Stufe um 25 Prozentpunkte zwischen 25 und 100 %. Signale frühestens am Open t+2 nutzen. Am ersten gemeinsamen Handelstag des Monats Zielbeträge aus vorherigem Schlussvermögen plus Zins nach Kaufreserve festlegen.
- Sync False handelt Krypto vor ETFs, je Gruppe Verkäufe vor Käufen. True verkauft am selben Termin zu jeweiligen Eröffnungskursen und kauft erst am nächsten gemeinsamen Termin zu dessen Eröffnungskursen. Kaufbeträge in USD bleiben ab dem Verkaufstag fix. Bei Cashmangel proportional kürzen. Cut_months zählt die Monate mit mindestens einer Kürzung. Die Verzögerung verändert auch die Kurse. Verfügbare Verkaufserlöse sind eine Modellannahme.
- Net_pct ist die Gesamtrendite. Calmar teilt die geometrische Jahresrendite durch den maximalen täglichen Rückgang ab Start inklusive Verkaufsreserve. An geschlossenen ETF-Tagen bleibt der letzte Schluss stehen. Modellkosten pro Seite für Gebühr, halben Spread und Slippage in Basispunkten 10/5/10 für Krypto und 2/4/4 für ETFs. Erster Kauf und letzter Verkauf enthalten. [FEDFUNDS](https://fred.stlouisfed.org/series/FEDFUNDS) aus #2268 zwei Monate verzögert minus 0,50 Prozentpunkte, mindestens null, täglich ACT/365 auf Vortagescash. Mult 2 verdoppelt Kosten und Zinsabschlag. Kein Kredit, keine persönlichen Steuern, FX, Verwahrung oder Finanzierung von Spotbeständen. ETF-Aufwand im Kurs.

## Marktpaare lesen

Down_beta ist die Regressionssteigung für negative Quellrenditen mit Konstante. Shock misst Fälle ab 1 % Quellverlust. Schlusszeiten liegen auseinander, insbesondere Krypto am UTC-Tagesende nach US-Börsenschluss. Tagesrenditen zwischen US-Handelstagen schließen bei Krypto auch Wochenenden ein. Diese Werte zeigen keine Kausalität.

Next_beta verwendet erst den nächsten gemeinsamen Handelstag von Eröffnung bis Schluss. Bei mindestens 1 % Quellverlust short, bei mindestens 1 % Quellgewinn long. Die 1- und 2-Spalten enthalten einfache bzw. doppelte Kosten mit zusätzlich 3 bzw. 6 Basispunkten pro Short. BP sind mittlere Netto-Basispunkte je aktivem Trade, 100 bp entsprechen einem Prozent. Keine echten Leihsätze, Derivate, Margin oder Liquidationen. Einseitiger asymptotischer HAC-Test über die kombinierten Tageswerte einschließlich Nulltagen unter Stress, Bartlett mit fünf Verzögerungen, Holm über 16 Richtungen pro Fenster. Keine Prüfungen anderer Schwellen.

## Reproduktion

Bekannte adjustierte Yahoo-Tagesdaten aus [Lauf 51116137425](https://github.com/Achi1984/meridian/actions/runs/51116137425), Artefakt 17572037400 mit begrenzter Verfügbarkeit. Beide Module prüfen den SHA-256-Wert der Eingabe. Im Studienordner mit Python 3.12 ausführen.

```sh
python3 -m unittest -v
python3 compare.py original.zip
python3 transmission.py original.zip
```
