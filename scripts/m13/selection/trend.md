# M13.14 und M13.15 · Ereignisvergleich

Mit pandas 2.2.3 und NumPy im Ausgabeordner `python trend.py DATENORDNER` ausführen. Eingaben sind die zusammengefügte events2329.csv aus #2329 und days0.csv bis days7.csv wie in #2348. `python -m unittest test_trend` prüft die Archive und synthetische Beispiele.

## Stichprobe

Die Listingalter zählen seit dem ersten beobachteten Handel des Binance-USD-M-Kontrakts. Pro Einstieg gelten 100 USDT Nominalwert, fünf Tage Haltedauer, 10 Basispunkte je Seite und die im Ereignisarchiv abgerechneten Fundingzahlungen. Unvollständige Fälle sind ausgeschlossen und in phases.csv als missing gezählt. Überlebens- und Datenlücken können das Ergebnis verzerren. Überlappende Positionen werden einzeln summiert. Es gibt keine Kontolimits, Stopps oder Liquidationen. Verluste über 100 USDT sind bei Shorts im Modell möglich.

- phases.csv enthält 7, 14, 30, 60 und 90 Tage nach Listing mit beiden Richtungen. Die BTC-Phase entspricht der Open-Änderung von D−31 bis D−1, über +5 % aufwärts und unter −5 % abwärts, sonst seitwärts.
- profiles.csv enthält Mediane nach Gewinn oder Verlust samt verfügbaren Fallzahlen. volM ist das mittlere Handelsvolumen D−6 bis D−2 in Mio. USDT, oi die prozentuale Veränderung des Open Interest am Vortag von 00 Uhr bis 23.45 Uhr UTC, fundingBP die letzte Rate vor Einstieg binnen 24 Stunden in Basispunkten, depth die kleinere Seite des letzten vollständigen Vortagsorderbuchs bei ±1 % in USDT.
- trend.csv verwendet alle 550 vollständigen Tag-60-Ereignisse mit Tageskursen und Funding. Für die Kontosimulation sind nur 549 mit zusätzlichen Minutendaten verfügbar. Momentum vergleicht den Open D−1 mit D−31. Der SMA-Vergleich nutzt die letzten 10 und 30 täglichen Opens bis D−1. Bei positivem Unterschied wird Long gewählt, sonst Short. Dies sind vereinfachte Trendfolgesignale auf dem gleichen Einstiegsraster.

## Einordnung

Bei 175 belegten Einstiegswochen erzielte durchgängiges Short im Modell +663,70 USDT vor dem Stresstest, Momentum +600,90 und SMA +478,16. Durchgängiges Long verlor 882,11 USDT. Die fünf besten positiven Einstiegswochen machten 22,07 % der positiven Wochensumme bei Short aus, bei den Trendsignalen jeweils rund 25,87 %. Der kombinierte Stress mit 20 Basispunkten pro Seite und Abzug der fünf besten positiven Einstiegswochen im teureren Lauf fiel bei allen vier Modellen negativ aus. Die Ereignissummen erlauben keine Aussage über die Rendite eines gemeinsamen Kontos oder eine statistisch gesicherte Überlegenheit.
