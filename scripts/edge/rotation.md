# Rotation in BTC-Aufwärtsphasen

Bei den ursprünglichen ETH-Paaren mit 96 Stunden Haltedauer steigt der Ergebnisbeitrag der jeweils 18 Wochen im Aufwärtstrend von −6,73 auf +34,97 USDT. **Rund 75 % der Veränderung entfallen auf Wochen, in denen ETH zuvor gegenüber BTC keinen Boden gewann** (−8,20 auf +22,95). Bei relativ starkem ETH steigt der Beitrag von +1,47 auf +12,02. Nur drei bzw. fünf solche Wochen reichen für den Ausschlusstest nicht aus.

| Eigenständige Simulation | Wochen | Netto | 2× | Ohne fünf | 2× ohne fünf |
|---|---:|---:|---:|---:|---:|
| Früh · alle Aufwärtswochen | 18 | −6,82 | −14,70 | −44,83 | −49,29 |
| Früh · ETH/BTC gestiegen | 3 | +1,52 | +0,69 | – | – |
| Früh · übrige | 15 | −8,33 | −15,38 | −45,99 | −49,85 |
| Spät · alle Aufwärtswochen | 18 | +34,18 | +28,71 | −4,44 | −8,26 |
| Spät · ETH/BTC gestiegen | 5 | +11,69 | +10,92 | – | – |
| Spät · übrige | 13 | +22,22 | +17,59 | −13,19 | −15,97 |

Jede Tabellenzeile startet für sich mit 1.000 USDT, Dezember 2021 bis Dezember 2023 bzw. Januar 2024 bis November 2026. Der Beitrag oben verwendet dagegen die damaligen Größen im vollständigen 96-h-Lauf. Die Werte daher getrennt betrachten. Die fünf besten Wochen werden je Kostenstufe separat bestimmt und ausgelassen, dann die Größen erneut berechnet. Die Aufwärtsphasen allein tragen den kombinierten Stress in keinem Zeitraum.

Nach [#2321](https://github.com/Achi1984/meridian/issues/2321) gilt BTC über 30 Tage bis Sonntag 00 UTC über +5 % als Aufwärtsphase. ETH/BTC steigt, wenn ETH von Freitag bis Sonntag 00 UTC besser abschneidet als BTC. Montag 00 UTC Einstieg. Das Merkmal fließt schon in die Paarwahl ein. Die Gruppierung ist deskriptiv, keine unabhängige Bestätigung und kein Beleg für reale Kapitalflüsse. 2027 bleibt reserviert.

[rotation.csv](rotation.csv) weist auch Brutto, Ausführungskosten (5 bp Gebühr und 5 bp Slippage pro Seite, verdoppelt im Stress) und gezahltes Funding (negativ bei Gutschrift) aus. DD nur auf Basis der Wochenabschlüsse. Die Schranke bound je Bein prüft konservativ den maximal möglichen stündlichen Markverlust samt Kosten, Funding und 5 % Margin.

Zur Wiederholung in scripts/edge genügt `python rotation.py`. Alle acht Netto- und Stresswerte der vollständigen ETH-Paarläufe werden gegen [#2317](https://github.com/Achi1984/meridian/pull/2317) geprüft. Zur Neuerstellung von rotation_input.csv dient `python rotation.py PFAD_WEEKEXIT PFAD_PRESSURE PFAD_BTC_CSV`. Verwendet wurden die vier entpackten Wochenarchive und entries.csv aus #2317 (9f8d941e), signals.csv aus #2315 (4454e9e6) sowie btc.csv aus #2320 (1704a47e).
