# M20.146–150 · Wo das Ausgangspaar Geld verlor

**Das frühe Minus stammt überwiegend aus 2023.** Bei 14 Basispunkten je Seite entfielen −5,02 USDT auf Einstiege 2022 und −79,02 USDT auf 2023. Im frühen Fenster zusammen waren die fünf Long-Märkte außerhalb von ALGO schon vor Kosten mit −122,04 USDT im Minus. ALGO brachte brutto +139,51 USDT. Nach Kosten reichte dieser Ausgleich nicht.

| Fenster | bp je Seite | Brutto | Kosten | Fundingaufwand | Netto | Netto je Einstieg |
|---|---:|---:|---:|---:|---:|---:|
| Früh | 7 | 17,72 | 80,28 | −54,31 | −8,25 | −0,05 |
| Früh | 14 | 17,47 | 153,68 | −52,17 | −84,04 | −0,46 |
| Spät | 7 | 1.270,87 | 139,32 | 15,83 | 1.115,72 | 4,48 |
| Spät | 14 | 1.269,25 | 278,34 | 15,82 | 975,10 | 3,92 |

**146–147.** Alle Beträge in USDT. Vom Brutto werden die modellierten Ausführungskosten und der Fundingaufwand abgezogen. Negative Fundingwerte sind hier Gutschriften. Die Spalte funding in [den Referenzdaten](../m20101/scenarios.csv) verwendet das umgekehrte Vorzeichen. Jede Verkaufsbuchung wurde aus Kursen und Funding nachgerechnet, alle vier Gesamtwerte je Kennzahl mit der Referenz abgeglichen. Die geänderten Kosten beeinflussen Folgegrößen und damit auch das Brutto.

**148–149.** Nettobeiträge bei 14 Basispunkten je Seite. Identische ALGO-Einstiege beider Teilkonten und ihre Teilverkäufe zählen zusammen einmal. Die Zuordnung folgt dem Einstiegsjahr und dem letzten abgeschlossenen BTC-Tageskurs vor dem Einstieg im Vergleich zum Mittel derselben und der 199 vorherigen Tageskerzen, jeweils UTC.

| Fenster | Teil | Einstiege | BTC unter SMA200 | BTC ab SMA200 | Gesamt |
|---|---|---:|---:|---:|---:|
| Früh | ALGO | 34 | 86,84 | −15,58 | 71,26 |
| Früh | Übrige Longs | 147 | −101,76 | −53,54 | −155,30 |
| Spät | ALGO | 74 | 108,41 | 422,65 | 531,06 |
| Spät | Übrige Longs | 175 | −1,15 | 445,19 | 444,04 |

**150.** Frühe Longs außerhalb von ALGO verloren in beiden BTC-Phasen Geld. Im jüngeren Fenster entfiel ihr Gewinn fast ausschließlich auf Einstiege ab dem BTC-Durchschnitt. Das Ergebnis ist deskriptiv. Es enthält unterschiedliche Positionsgrößen und Handelsfrequenzen. Die Zeiträume reichen vom 29.01.2022 bis 31.12.2023 sowie vom 29.01.2024 bis 30.11.2026. Für die fünf Long-Märkte wechselt der Handelsplatz von Binance zu OKX. [Der frühere Handelsplatzvergleich](../m2081/venue.md) ergänzt die Einordnung. Aus der Zerlegung allein lässt sich keine Ursache ableiten.

[Alle Gruppen](attribution146.csv) enthalten nur beobachtete Kombinationen. Die Summenzeilen überlappen sich. Jedes Fenster beginnt mit 1.000 USDT, ohne jährlichen Neustart.
