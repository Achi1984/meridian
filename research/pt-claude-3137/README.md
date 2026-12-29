# PT01/PT02 – methodische Gegenrechnung (#3137)

Rein synthetisch und offline. Keine Datenabfrage, keine 2027-Daten, keine Order, keine Schwellenoptimierung. Die Definitionen von #3136 (Head 1f71583) und #3118/#3121 lagen im Repo nicht vor. Sie sind aus dem Auftrag abgeleitet. Weicht #3136 ab, sind Regeln und Fälle anzupassen.

## Annahmen
- Faktoren: BOS plus F1–F4. Fehlender Faktor zählt als **nicht erfüllt**. Die Gelegenheit bleibt im Nenner.
- **PT01:** Baseline = BOS. Kandidat = Pflicht-BOS und mindestens 4 von 5. Der Kandidat ist eine Teilmenge der Baseline. Jeder Unterschied entsteht nur durch **vermiedene** Trades.
- **PT02:** je ein Nicht-BOS-Faktor weg (vier Varianten). Dann gilt BOS und mindestens 3 von 4 der übrigen.
- Gleiches Universum, gleiche Zeit, gleiche Kosten (Netto in R bei 1R Risiko). Fehlende Ausführung (`net=None`) ist kein Trade, bleibt aber im Nenner.
- Risikobudget bei Korrelation: höchstens 1 Trade je Cluster, gewählt nach Zeit und ID, nie nach Ergebnis.

## Kennzahlen
Vermiedene und übernommene Trades, Netto je Gelegenheit (Σ Netto / N), Netto je Trade, Δ je Gelegenheit gegenüber der Baseline, Ergebnis ohne die 5 besten Trades, vermiedenes Netto bei Datenlücken.

## Fünf Fälle plus drei Ergänzungen (von Hand gerechnet, im Test fixiert)
| # | Fall | Handrechnung | Befund |
|---|---|---|---|
| 1 | keine Trades | Baseline (+2−1)/2 = 0,5. Kandidat 0 Trades, Netto 0, Netto/Trade nicht definiert | Δ = −0,5. Kein Nachweis, nur Untätigkeit. Nie als „0 Verlust“ oder Gewinn werten. |
| 2 | Verlustfilter | Baseline +1−2−2+1 = −2. Kandidat 2 Trades, +2 | Netto/Gel. 0,5 gegenüber −0,5. Δ = +1,0 bei 2 Vermiedenen (−4) |
| 3 | Gewinnfilter | Kandidat −1. Vermiedene +3, +3 | Δ = −2,0 je Gelegenheit. Der Filter zerstört Edge. |
| 4 | fehlende Daten | Kandidat +4, vermiedener Verlust c = −2, N = 4. 1,0 gegenüber 0,5 | Der Vorteil +0,5 stammt komplett aus einer Datenlücke und gilt nicht als Filtergewinn. Ersatzloses Streichen von c ergäbe 4/3 und ist unzulässig. |
| 5 | fehlende Ausführung | N = 2, ein Trade +1 | 0,5 je Gelegenheit. Der Trade ohne Ausführung ist weder Gewinn noch Verlust. |
| 6 | Korrelation | 3 Signale eines Ereignisses je −1 | roh −3, mit Cluster-Deckel −1. Ohne Deckel ist die Belastung dreifach. |
| 7 | Top-5-Stress | 5×+10, 5×−1, 10×+0,5. Kandidat +45, ohne Top 5 = −5. Baseline 50, ohne Top 5 = 0 | Der Filtervorteil existiert nur über 5 Ausreißer und fällt ohne sie. |
| 8 | PT02-Ablation | (T,T,T,F,F): PT01 nein. Ohne F3 oder F4 ja (3 von 4). Ohne F1 oder F2 nein. Ohne BOS nie | Die Ablation lockert die Regel und fügt Trades hinzu. Gegenüber PT01 deshalb nur bei gleichem Universum und Budget vergleichen. |

## Falsifikationsregeln (vorab, keine Optimierung)
1. PT01 gilt als **nicht belegt**, wenn Δ je Gelegenheit ≤ 0, wenn Δ ohne die Top-5-Trades ≤ 0 oder wenn der Vorteil überwiegend aus Datenlücken (`avoided_net_missing`) stammt.
2. Netto je Trade allein reicht nicht. Weniger Trades erhöhen den Durchschnitt mechanisch. Maßgeblich ist Netto je Gelegenheit bei gleichem Risikobudget.
3. PT02: Ein Faktor ist nur dann „tragend“, wenn sein Weglassen Netto je Gelegenheit gegenüber der vollen Regel verschlechtert. Vier Einzelvergleiche, keine Mehrfachwahl des besten. Mit 4 Tests ist auf Mehrfachtests zu korrigieren.
4. Schwellen (4/5, 3/4) bleiben fix. Keine Variation und keine Auswahl nach Ergebnis.

## Offen
Echte Fallzahlen, Kostenmodell und Cluster-Definition von #3136 fehlen hier. Diese Gegenrechnung belegt die Methode, aber keine Wirksamkeit.

## Test
`cd research/pt-claude-3137 && python3 -I -m unittest -v` (8 Tests, nur Standardbibliothek)
