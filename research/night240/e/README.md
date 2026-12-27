# M19.231–235 · Zwei getrennte Kapitalhälften

Refs #2778, #2787. **Keine der acht Kombinationen besteht die vorab festgelegten Hürden.** Gegen das jeweilige ungeteilte Ausgangskonto bestanden 0 von 112 Vergleichen. Die niedrigeren realisierten Rückgänge allein reichen nicht aus.

| Fenster | bp je Seite | Netto positiv | Ohne gemeinsame Top 5 positiv | Beitrag in Verlustwochen positiv | Beitrag ohne Zusatz-Top 5 positiv |
|---|---:|---:|---:|---:|---:|
| 2022–23 | 7 | 4/8 | 0/8 | 4/8 | 1/8 |
| 2022–23 | 14 | 2/8 | 0/8 | 4/8 | 1/8 |
| 2024–26 Binance | 7 | 8/8 | 8/8 | 3/8 | 1/8 |
| 2024–26 Binance | 14 | 8/8 | 6/8 | 1/8 | 0/8 |
| 2024–26 OKX | 7 | 8/8 | 8/8 | 3/8 | 1/8 |
| 2024–26 OKX | 14 | 8/8 | 6/8 | 1/8 | 0/8 |

[48 Fälle](portfolio235.csv). Fenster und Handelsplätze überlappen. Nur der variable Teil der Rotation 183 wechselt die Börse. ALGO und die vier Binance-Zusätze sind in beiden späten Auswertungen identisch. Der Preisproxy beweist keine Liquidationen.

- **231** Pearson-Korrelation realisierter Wochenbeträge von −0,505 bis +0,199 über alle 101 bzw. 149 berührten ISO-Wochen UTC ab 29.01.2022 bis Ende 2023 bzw. 29.01.2024 bis einschließlich 30.11.2026. Inaktiv bedeutet null. shared zählt Wochen mit beidseitigen Verkäufen. Wenige Überschneidungen begrenzen die Aussagekraft.
- **232** Bei 14 bp trägt der BTC-Preisproxy in den 42 Verlustwochen der halben OKX-Rotation +15,01 USDT bei. Eine Woche hilft, eine schadet. Ohne die fünf besten Wochen des Zusatzes bleiben −3,82. ETH-Proxy und beide Carry-Modelle tragen dort bereits vor Abzug negativ bei.
- **233** no5 entfernt die fünf besten aktiven Wochen der Summe, no5extra die des Zusatzes aus dessen Ergebnis, no5fullbase und no5halfbase die Referenzwochen aus der Summe. Bei höchstens fünf aktiven Wochen bleibt der eigene Rest undefiniert. Kein nachträgliches Ändern der Positionsgrößen.
- **234** Je 500 USDT für ALGO oder Rotation mit eigener Losrundung und für einen proportional halbierten Zusatz. Keine Kapitalverschiebung. Die halbe OKX-Rotation mit BTC-Proxy erreicht bei 14 bp +689,45, nach gemeinsamen Top 5 +318,94. Die volle Rotation erreicht +1.244,43 bzw. +501,65.
- **235** Realisierter Drawdown nach Saldierung zeitgleicher Ausstiege im Beispiel 5,52 % gegenüber 12,71 %. Offene Positionen, Markpreisabweichungen, tatsächliche Fills und Intraperiodenverluste bleiben ungemessen.

[Hürden](gates235.csv) und [112 Einzelvergleiche](windows235.csv) aus neu gestarteten Konten mit Originalpräzision. Zwei Kostenstufen mal sieben Fenster gemäß study210.GATE, zusätzlich 2024–25 und 2026 je Börse. Unverändertes study145.qualifies gegen ALGO, Rotation, eigene volle Basis und deren ATR-Version. Positives Netto, mindestens 90 % des Referenzgewinns, kein höherer realisierter Drawdown, positiver und besserer Rest nach eigenen Top 5 und positiver Rest nach Referenz-Top 5. Maximal 0,000009 USDT Nettodifferenz zu den gerundeten Exporten. Keine neue Parametersuche.

Im Verzeichnis dieser Datei mit dem absoluten Pfad zu scripts/m19100 als M19 ausführen. Nur gates.py benötigt zusätzlich die vollständigen lokalen M19-Archive wie für M19.210 und #2783.

```sh
export PYTHONPATH="$M19"
python portfolio.py "$M19"
python gates.py /tmp
python -m unittest -v test_portfolio
```
