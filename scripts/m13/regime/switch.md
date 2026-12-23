# M13.18 · Richtungswechsel am Tag 90

**Keine Freigabe.** Bei 531 vollständigen Paaren ergaben Short am Tag 60 und Long am Tag 90 zusammen +663,30 USDT. Zweimal Short ergab +47,80 USDT. Der Richtungswechsel schnitt in 45,20 % der Paare besser ab, der Median der Differenz lag bei −2,50 USDT. Wenige große Gewinne beeinflussen den Mittelwert. Unter doppelten Kosten ohne die fünf besten positiven Einstiegswochen blieben −367,79 gegenüber −917,14 USDT. Bei fallendem BTC am Tag 60 lag der Wechsel sogar vor diesem Stresstest 141,10 USDT hinter zweimal Short.

## Stichprobe und Grenzen

- Von 563 erfassten Tag-60-Ereignissen waren 550 auswertbar. Am Tag 90 waren es 534 von 555. Die spätere Verfügbarkeit entscheidet ausschließlich über den rückblickenden Paarvergleich. Im uneingeschränkten Tag-60-Vergleich bleiben alle 550 auswertbaren Fälle enthalten. Short ergab dort +663,70 USDT, in der Teilmenge mit beiden Ereignissen +462,04 USDT. Die Differenz zeigt den Einfluss der Stichprobenauswahl.
- Jeder Kontrakt trägt zwei getrennte Fünftagespositionen von je 100 USDT Nominalwert bei. Die 25 Tage dazwischen bleiben frei. Die Summen enthalten Funding und 10 bzw. 20 Basispunkte je Seite. Beide Strategien haben identische modellierte Kosten pro Kontrakt. Der Unterschied kommt allein von der Richtung an Tag 90. Keine gemeinsame Kapitalgrenze, keine Stopps oder Liquidationssimulation. Keine Beimischung in das Konto ohne passende Minutendaten.
- switch_legs.csv zeigt beide Richtungen mit allen verfügbaren Ereignissen und auf der Schnittmenge. Maßgeblich ist die BTC-Phase bei jedem jeweiligen Einstieg. switch_pairs.csv vergleicht beide Abfolgen nach der BTC-Phase am Tag 60. BTC-Open von D−31 bis D−1 unter −5 % gilt als abwärts, über +5 % als aufwärts, sonst seitwärts.
- Early endet vor 2024, late beginnt am 01.01.2024 UTC. 15 Paare über diese Grenze zählen ausschließlich im Gesamt- und Phasenvergleich. Der Stress zieht aus jedem doppelt belasteten Lauf die fünf höchsten positiven Wochensummen ab. Jede Position zählt zur tatsächlichen Einstiegswoche ab Montag.

Mit Python 3.12, pandas und NumPy im Ausgabeordner `python switch.py DATENORDNER` mit der unveränderten events2329.csv aus #2329 ausführen. `python -m unittest test_switch` prüft Wochen, Zeitgrenze und Summen.
