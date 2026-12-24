# Meridian M13.81–85 · Wie breit tragen die Gewinne?

24.12.2026 · [Vorabplan #2393](https://github.com/Achi1984/meridian/issues/2393) · [Claude #2394](https://github.com/Achi1984/meridian/issues/2394) · [Basis #2392](https://github.com/Achi1984/meridian/pull/2392)

**Entscheidung** — Die feste 50:50-Aufteilung bleibt ein Forschungskandidat. Sie hält dem kombinierten Stress am besten stand. Die unabhängige Bestätigung der Ordergrößen fehlt und keiner der sieben Tests erreicht nach Korrektur das festgelegte Niveau. Keine Änderung an Bots oder Vorwärtstests. 2027 bleibt reserviert.

## M13.81 · Welche Größen lassen sich belegen?

Für **0 von 172** historischen Positionen sind in den geprüften Quellen alle Mengenfilter für sämtliche Orderzeitpunkte belegt. Das ist eine Lücke in der Dokumentation. Über tatsächliche Ablehnungen lässt sich daraus keine Quote ableiten. [Belege und Beispiele](evidence.md) · [Prüfung](filters85.py) · [Mengenbilanz](audit.csv)

Die Datei historical.csv hat deshalb nur eine Kopfzeile. Die Prüfung erwartet UTC-Gültigkeitsintervalle, Veröffentlichungszeit und Quellen je Orderzweck. Sie prüft ein eindeutiges Intervall vom Beginn inklusive bis Ende exklusive. Mengen sind in Basiseinheiten und Wertgrenzen in USDT einzutragen. Ein bestandener Mengencheck würde weitere Prüfungen von Preis, Deckung und Ordertyp erfordern. Neue Belege erfordern eine eigene Auswertung.

**Modellannahmen.** D7-Shorts im neutralen BTC-Band aus [M13.70](../ok70/README.md), 120 Stunden, Stopp 10 %, bisherige Funding-Regel. Feste Nominale je Kostenlauf, kein Wiederanlegen der Differenzen. OKX mit ganzen Kontrakten aus Vorstundendaten, Binance mit übereinstimmenden beobachteten Stunden- und Tagesrastern. ALL ist ein Index, NAORIS hat kein gesichertes Raster. Beide entfallen. Die Preise und Funding-Näherungen stammen aus den früheren Simulationen. Es gibt keine neuen Börsenabrechnungen.

Wir runden Einstieg und Halbierung ab. Ein Teilrückkauf entfällt, wenn Teil oder Rest unter 5 USDT liegen. Claude prüft die Teilmenge unabhängig. Ein Endkauf erfolgt im Modell immer, auch unter dieser angenommenen Grenze. Im Standardlauf mit vollem Budget bleiben 41 OKX- und 129 Binance-Trades. 8 von 8 bzw. 13 von 16 geplanten Halbierungen kommen zustande. Zwei Schlusskäufe bei Binance unterschreiten 5 USDT. Im Mix entfallen beim halben Nominal zusätzlich 12 Einstiege und acht Schlusskäufe liegen unter 5 USDT.

## M13.82 · Einzelne Gewinner und Marktphasen

[Netto in USDT](results.csv) je 1.000 USDT über das ganze Untersuchungsfenster vom 01.12.2021 bis 30.11.2026 UTC. Die Beiträge gleicher Symbole werden vor dem Ranking zusammengefasst. Anteile beziehen sich auf die Summe positiver Symbolbeiträge. Die Ausschlüsse werden getrennt berechnet.

| Modell | Netto | Stärkstes Symbol | Anteil Top 1 / 5 | Ohne Top 1 | Ohne Top 5 | Ohne 5 beste Wochen |
|---|---:|---|---:|---:|---:|---:|
| OKX | 119,47 | BLUAI | 11,7 / 46,3 % | 97,68 | 33,38 | 25,08 |
| Binance | 143,31 | NEIROETH | 7,7 / 23,3 % | 114,12 | 55,34 | 28,39 |
| Mix | 129,24 | NEIROETH | 9,1 / 22,4 % | 105,36 | 70,13 | 42,62 |

[Marktphasen und Jahre](phase.csv) — Innerhalb des bereits ausgewählten ±5-%-Bandes betrachten wir die BTC-Bewegung von D−31 bis D−1. Bei negativem Vorlauf entstehen im Mix 58,83 USDT aus 78 Trades, bei flachem oder positivem Vorlauf 70,41 aus 80. Das erlaubt keine Aussage zu starken Bullen- oder Bärenmärkten. Auf 2025 entfallen 64,57 USDT bei 78 von 158 Trades. 2026 bis Ende November bringt der Mix 7,91 USDT bei 19 Trades, Binance allein −6,04 bei 15. Die beiden Börsen haben unterschiedliche Listinghistorien.

## M13.83 · Trendfolge

Zwei Regeln lassen D7-Shorts nur zu, wenn der kürzere BTC-Durchschnitt unter dem längeren liegt oder das 20-Tage-Momentum negativ ist. Alle Signale nutzen nur Tageseröffnungen bis zum Vortag. Ausgelassene Positionen bleiben in Cash.

| Regel | OKX netto | OKX Stress | Binance netto | Binance Stress |
|---|---:|---:|---:|---:|
| Basis | 119,47 | 19,26 | 143,31 | 20,69 |
| SMA 10/40 | 71,49 | −20,34 | 85,28 | −17,88 |
| Momentum 20 | 81,31 | −6,27 | 47,26 | −55,43 |

Die [eigenständigen BTC-Preisvergleiche](btc.csv) wechseln bei positivem Signal in Long, sonst in Cash. Je 50 USDT Einstiegsnominal, Ausstieg spätestens am 30.11.2026 zur Eröffnung, Kosten je Seite, ohne Funding. Die fünf besten Trades liefern 86,0 % bzw. 65,5 % der positiven Handelsbeiträge. Ohne sie fallen die Ergebnisse von +50,90 auf −42,26 bzw. +29,59 auf −75,10 USDT. Trades und aggregierte Coin-Beiträge sind verschiedene Bezugsgrößen. Diese Muster dienen zur Einordnung der Gewinnverteilung. Risiko, Haltedauer und Markt sind verschieden.

## M13.84 · Verteilung auf zwei Börsen

500 USDT je Börse, jede Position neu aus halbem Zielnominal gerundet. OKX trägt 58,47 und Binance 70,77 USDT bei. 21 gemeinsame Symbole, 29 Wochen mit Beiträgen beider Börsen, davon neun mit beidseitigem Verlust. [Korrelation](overlap.csv) über alle Kalenderwochen 0,32 und über gemeinsam aktive Wochen 0,39. Beide Seiten nutzen dieselbe Strategie. Die Wochenzuordnung folgt dem Einstieg und misst keinen zwischenzeitlichen Kontorückgang.

## M13.85 · Robustheit

10 Basispunkte pro Seite, im Stress 20 pro Seite und Ausschluss der fünf höchsten positiven UTC-Einstiegswochen des teureren Laufs. Mix mit doppelten Kosten +121,65 USDT, nach Wochenausschluss **+37,66 USDT**. 20.000 zirkuläre Bootstrap-Ziehungen mit Vierwochenblöcken auf den zentrierten Wochensummen. Einseitiger Test des Gesamtergebnisses gegen null. Für den Mix ergibt sich p = 0,0068 vor und 0,8296 nach Holm über [129 Versuche](family.csv). Keine Signifikanz bei 5 %. Dieser Test bewertet weder eine Überlegenheit des Mixes noch eine universell zulässige Gewinnkonzentration.

[Nachträgliche Diagnosen](sensitivity.csv) — Die acht Trades mit kleinen Endkäufen liefern +17,42 USDT. Bei vollständigem Ausschluss dieser Trades verbleiben im Mix +111,82 USDT und im jeweiligen Stresslauf +24,90 USDT. Dies nutzt spätere Informationen und ist als Einstiegsregel unzulässig. Separat auf gemeinsame Kalenderjahre ab 2024 beschränkt ergeben sich im Stress +24,57 im Mix, +19,26 bei OKX und −9,05 bei Binance. Die Kalendertage und Coins bleiben unterschiedlich.

## Reproduktion

Mit den historischen Eingabedateien der Vorgänger aus dem Ordner ok85 ausführen. ledger0 bis ledger6 enthalten alle Anfragen einschließlich der Ausschlüsse. Die BTC-Berechnung nutzt vor dem Start 40 Tage Aufwärmdaten.

```sh
python study85.py
python trend85.py
python sensitivity85.py
python -m unittest discover
python -m unittest discover -s independent85
```
