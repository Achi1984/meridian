# Guide20 · 20 Futures im Vergleich

**Keine Freigabe.** Die Trendregel hängt stark an 2024 und wenigen Gewinnen. Der OI-Filter ist eine prüfenswerte Hypothese für Long-Umkehr. 75 der 76 Trades waren Long. Für Short ist ein einzelner Trade keine Entscheidungsbasis.

[Vorabfestlegung](PLAN.md) · [Marktergebnisse](markets.csv) · [Einzeltrades und Abdeckung](ledger.txt) · [Meridian-Referenzen](leaders.md)

## Historische Grundregeln

Binance USD-M USDT von Jänner 2024 bis November 2026. Alle 60 Marktjahre sind enthalten. 511.200 Stundenkerzen, 127.800 native Vierstundenkerzen und 63.900 Fundingzahlungen. Das feste Universum ist rückblickend ausgewählt. Die Märkte und Zeitfenster sind bekannt, gleichzeitig gehaltene Trades hängen zusammen. R bezeichnet den anfänglichen Stopabstand samt geplanten Kosten. Die Summe misst keine Kontorendite.

| Regel | Trades | Netto R | R je Trade | Doppelte Kosten R | Dreifache Slippage R | Ohne beste 10 R |
|---|---:|---:|---:|---:|---:|---:|
| Trend 4h | 1990 | 219,89 | 0,1105 | 145,78 | 164,31 | −50,63 |
| Umkehr 1h mit OI | 76 | 9,37 | 0,1232 | 7,43 | 7,92 | −4,47 |
| Umkehr ohne OI-Schwelle | 538 | −1,05 | −0,0019 | −26,19 | −19,90 | −22,49 |

| Regel | 2024 | 2025 | Jan–Nov 2026 | Long | Short | Ohne besten Markt |
|---|---:|---:|---:|---:|---:|---:|
| Trend | 217,39 | −72,84 | 75,33 | 211,27 | 8,62 | 134,29 |
| Umkehr mit OI | 3,00 | −0,04 | 6,41 | 9,30 | 0,07 | 5,81 |
| Umkehr ohne OI-Schwelle | −17,28 | −4,23 | 20,47 | −0,32 | −0,73 | −11,78 |

13 Märkte waren im Trend positiv. XRP lieferte 85,60 R. Die 17 zusätzlichen Märkte lieferten 172,00 R aus 1695 Trades. Ohne 2024 bleiben insgesamt 2,49 R und bei doppelten Kosten −48,32 R. Allein der beste Einstiegstag erklärt 104,26 R. Ein nachträgliches Beschränken auf Gewinner würde die Aussage verzerren.

Bei 2215 großen Bewegungen mit hohem Volumen waren 2213 vollständige OI-Fenster vorhanden. 133 erfüllten die Schwelle vor weiteren Filtern. 76 abgeschlossene Umkehrtrades verteilen sich auf 34 Zeitpunkte an 27 UTC-Tagen. 18 dieser Tage waren zusammen je Tag positiv. Ohne besten Einstiegstag bleiben 5,86 R. Beide Gruppen verlangen alle fünf stündlichen OI-Stände. Sie überschneiden sich und können aufgrund belegter Positionen voneinander abweichen. Ein Rückgang des Open Interest zeigt Positionsabbau. Wer liquidiert wurde, ist daraus nicht erkennbar. Es fehlen zeitgerechte Nachrichten, echte Liquidationsbelege, historische Spreads und unabhängige Zweitkurse. Keine kausale oder statistisch unabhängige Bestätigung.

## Vergleichskonto Jänner bis November 2026

1.000 USDT, 3 % Nominal je Termin, gleichmäßig auf zeitgleiche Einstiege verteilt. Je Regel ein Korb bis zur letzten Ausstiegskerze ohne Überlappung. Ohne besten Termin wird das identische Protokoll ohne dessen Ergebnis gerechnet. QT341 early stammt aus #3594 mit drei Coins je Korb. Die Haltezeiten, Anzahl der Positionen, Markpreisprüfungen und Risiken sind unterschiedlich. Gleiches Nominal ist kein identisches Verlustrisiko.

| Endstand USDT | Termine | 11 bp je Seite | 22 bp je Seite | 11 bp ohne besten Termin |
|---|---:|---:|---:|---:|
| Trend | 56 | 1012,95 | 1009,22 | 999,21 |
| QT341 early | 37 | 1008,88 | 1006,41 | 997,17 |
| Umkehr mit OI | 6 | 1003,06 | 1002,66 | 1001,10 |
| Umkehr ohne OI-Schwelle | 65 | 1000,13 | 995,84 | 998,23 |

Auf Einzeltrade-Ebene bei 7 bzw. 14 bp je Seite erzielte Trend über 615 Einstiege 34,55 bzw. 20,62 bp je Nominal, ALGO 120 mit BTC-Aufwärtsfilter über 62 Einstiege 34,61 bzw. 20,57 bp und ALGO 240 mit Filter über 55 Einstiege 1,08 bzw. −12,94 bp. Trend und ALGO 120 liegen hier praktisch gleichauf. Andere Haltedauern und überlappende Positionen schließen eine direkte Rangfolge aus. WLD und RE134 bleiben wegen Zeitstempelproblemen bzw. anderer Anlageklasse separat in leaders.md.

## Nachrechnung

[Stundenlauf](https://github.com/Achi1984/meridian/actions/runs/53175783676) und [native 4h](https://github.com/Achi1984/meridian/actions/runs/53176092271). Die erste 4h-Aggregation aus Stundenkerzen ergab 220,02 R. BTC und DOGE wichen 2024 ab. Für Vergleichbarkeit gilt die unveränderte native Rechnung aus #3593. Alle 295 ursprünglichen Einstiegstermine und Netto-R stimmen innerhalb 1e-8 überein. Das Ende eines Trades ist als Beginn der Ausstiegskerze protokolliert. Preise sind Modellwerte. Kosten je Seite 8, 16 oder 14 bp. Funding an der vorigen Schlussbewertung. Keine Wiederverwendung dieser Ergebnisse als unabhängige Daten.

Mit Python 3.12 im Verzeichnis python3 report.py und python3 dependence.py ausführen. Für neue Rohdaten markets.py und direct.py jeweils mit 0 bis 3 aufrufen und die Ausgaben je Programm in hourly.txt bzw. native.txt zusammenführen. Erst nach vollständigem Abruf combine.py in einer Arbeitskopie ausführen. META enthält Markt, Jahr, Stunden- und Fundinganzahl, Anzahl der OI-Tagesarchive, fehlende Archive, Filterzahlen und beide Quelldigests. FILL enthält pro Regel die Modellabschlüsse. Am Ende des Kalenderabschnitts wird Trend liquiditätsunabhängig zum Schluss bewertet, Umkehr braucht zwölf Folgestunden.

[Claude #3596](https://github.com/Achi1984/meridian/blob/baed83b9232725accac03b45c240b13df34cda2a/research/guide20-claude/netto_r.py) als netto_r.py neben checks.py liefert 7812 übereinstimmende Netto-R-Werte. Die Funktion net_r mit explizitem Kostensatz nutzen. Der zusätzliche Helfer cost_stress addiert fälschlich 14 zu 16 bp und wurde ausgeschlossen. [Copilot #3598](https://github.com/Achi1984/meridian/blob/9c8796c11c3d3c021e1bc7c253674dc9c3b3106d/research/guide20-copilot/flush.py) als cop_ref.py neben compare_ref.py bestätigt 108 synthetische Grenzfälle. Die Referenz prüft nur OI-Endpunkte. Unsere Auswertung verlangt zusätzlich alle Zwischenstände. Beide Prüfungen sind begrenzt auf Rechenweg bzw. Signalgrenzen. Keine Änderungen an laufenden Systemen.