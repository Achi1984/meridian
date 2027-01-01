# TTF91–120 | Marktbreite, Funding und Open Interest

[Vorabplan #3835](https://github.com/Achi1984/meridian/issues/3835) auf #3834. 2022–2026 sind vollständig bekannte Entwicklungsdaten. Die Zielmarke von maximal 20 % Drawdown ist keine optimierte Schwelle. Keine Änderung an Betrieb, Konten oder Strategien außerhalb dieses Ordners.

## Regeln und Zeitpunkte

1000 USDT Spot, Cash unverzinst, kein Hebel. Wöchentliche TTF30-Ziele aus dem letzten abgeschlossenen Sonntag. Kauf zum Montag-Open UTC, tägliche Entscheidungen vor dem jeweiligen Open, 7 oder 21 Basispunkte je Kauf und Verkauf einschließlich modellierter Reibung. Im Verzögerungstest 21 bp und jeder Auftrag einen Tag später bei gleichem Informationsstand. Terminaler Verkauf am letzten Close. Drawdown ab Start nach täglichem Schluss. Keine Intraday- oder Orderbuchgarantie.

- TTF91–95 kombiniert TTF70 am Montag mit TTF40 am Dienstag bis Sonntag. Die BTC-Derivatewarnung halbiert das Wochenziel. Die erste positive BTC-Siebentagesrendite bei weniger der fünf Altcoins über SMA50 als sieben Tage zuvor halbiert die verbleibenden Stückzahlen einmal zusätzlich. Beide Signale können die Position auf ein Viertel reduzieren.
- TTF96–100 prüft die BTC-Derivatewarnung täglich. Erste Warnung halbiert einmal bis Wochenwechsel. Kein zusätzlicher Marktbreitenfilter in dieser Kontrolle.
- TTF101–105 halbiert am Montag jede Zielposition anhand der eigenen Derivatewarnung. by_coin vergleicht Wochen mit dem jeweiligen Altcoin gegen TTF70. delta_pp summiert Differenzen der Portfoliowochen in Prozentpunkten ohne Wiederanlage. Ersatzpositionen und Wechselkosten können die Zuordnung beeinflussen.
- TTF106–110 halbiert einmal bei gleichzeitiger Marktbreiten- und BTC-Derivatewarnung, auch am Montag. Keine weitere Reduktion bis Wochenwechsel.
- TTF111–115 baut nach TTF110 einmal bei der ersten gemeinsamen Entwarnung wieder auf. Nur der je Coin reservierte Betrag wird inklusive Kaufgebühr eingesetzt. Bei Halbierung zum Wochenstart entspricht er dem ausgelassenen Nettoziel, unter der Woche dem Nettoverkaufserlös. Wochenwechsel setzt alle Zustände zurück.
- TTF116–120 umfasst Kostenstress, Verzögerung, Jahresrenditen, Gebührenprüfung und Replikation. impact vergleicht die Wochen wie TTF60, für tägliche Varianten gegen paired_base. Die Wochen beginnen vor der Umschichtung und enthalten deren Kosten.

Die Derivatewarnung gilt bei positiver Summe der 21 Fundingraten über sieben Tage und gestiegenem Open Interest gegenüber dem Stand sieben Tage zuvor. Binance USD-M, letzter Tag jeweils zwei Kalendertage vor dem Entscheidungstag, OI um 23:55 UTC. Funding dient nur als Indikator. Es fallen keine Fundingzahlungen im Spotkonto an. Die Marktdaten sind historische Archive, tatsächliche damalige Veröffentlichungslatenzen und Fills sind nicht belegt.

## Wiederholung

Python 3.11+ und curl, Arbeitsverzeichnis research/ttf120. Ohne externe Rohdaten laufen `python -m unittest` und `python verify120.py`. Für die vollständige Neuberechnung sechs Spot-CSV wie in ../ttf30 beschrieben in data/ bereitstellen. `mkdir -p data oi && python inputs120.py && python replay.py && python verify120.py`. Die öffentlichen Binance-Vision-Archive werden zwischengespeichert. Prüfsummen für Spotdaten und TTF90-Journal werden vor der Auswertung geprüft. weekly.csv enthält die 7-bp-Renditen, alerts.csv die verwendeten Indikatoren und buys.csv die Wiederkäufe aller Kostenläufe. Bei identischem Basiskauf und Stresskauf kann sich der Tag wiederholen.

## Ergebnisse

| Vollständiger Zeitraum | Ende USDT | Maximaler Rückgang | 21 bp | 21 bp + 24 h |
|---|---:|---:|---:|---:|
| Basis | 2854,27 | −43,37 % | 2652,91 | 2781,13 |
| TTF40 | 3193,07 | −37,71 % | 2906,80 | 2791,68 |
| TTF70 | 2883,84 | −30,18 % | 2624,67 | 2672,24 |
| TTF95 Kombination | 2976,43 | −28,10 % | 2688,05 | 2560,57 |
| TTF105 je Coin | 2119,95 | −31,94 % | 1940,76 | 2273,85 |

Die Kombination reduziert den Drawdown gegenüber TTF40 um 9,62 Prozentpunkte, kostet aber 216,64 USDT. Ihr Vorteil beim Endwert gegenüber der Basis kehrt sich verzögert um. 2024 trägt besonders viel zur Differenz gegenüber der Basis bei. Das Ziel von 20 % bleibt verfehlt.

## Lücken und Gegenprüfungen

Vier fehlende BTC-OI-Werte um 23:55 UTC betreffen sieben Entscheidungen in sechs Wochen. Kein Ersatz durch ältere Beobachtungen. Nur für die täglichen Vergleiche bleiben diese Wochen auch in den Kontrollen vollständig in Cash. Die Auswahl kennt die Verfügbarkeit im Nachhinein, ist also diagnostisch. Ergebnisse nicht mit der vollständigen Reihe vermischen.

| Vergleich mit gleichen Lücken | Ende USDT | Maximaler Rückgang | 21 bp | 21 bp + 24 h |
|---|---:|---:|---:|---:|
| Basis | 2256,54 | −46,60 % | 2092,48 | 1964,13 |
| Kombination | 2573,88 | −28,55 % | 2324,48 | 1963,52 |
| Täglich Funding/OI | 1522,87 | −35,45 % | 1355,40 | 1415,87 |
| Gleichzeitige Warnung | 2286,61 | −40,71 % | 2103,47 | 1952,67 |
| Mit Wiederaufbau | 2490,80 | −40,40 % | 2280,96 | 1839,73 |

Zusätzlich prüft `python sensitivity.py` mit den Spotdateien alle 128 binären Belegungen der sieben unbekannten Warnungen bei 7 bp ohne Wochenausschlüsse. bounds.json zeigt konservative Grenzen, keine beobachteten Renditen. Die möglichen Pfade müssen nicht alle gemeinsam mit denselben OI-Werten realisierbar sein. Der Wiederaufbau erreicht 3003,33 bis 3149,61 USDT bei −36,79 % Drawdown. Keine tägliche Variante erreicht 20 % Drawdown.

Neun lokale Tests. Die drei Kontrollen stimmen in allen Kostenszenarien mit TTF90 überein. Unabhängige Bisektion bestätigt die drei TTF95-Rechnungen. Copilot #3838 stimmt bei 45 Wiederkäufen bis auf Rundung überein. Claude #3837 ist separat angefragt.
