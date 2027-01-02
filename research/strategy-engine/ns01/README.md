# NS01 · BTC-Intraday-Momentum

[Vorabplan und Grenzen](https://github.com/Achi1984/meridian/issues/3953) · [Studie zur volumenbasierten Sitzung](https://research.birmingham.ac.uk/en/publications/bitcoin-intraday-time-series-momentum/)

Eigene Variante mit fester UTC-Grenze. Steigt BTC/USDT am Binance-Spotmarkt von 00:00 bis 00:30, kauft das Modell für 1.000 USDT um 23:30 und verkauft um 00:00. Vergleich mit täglichem Einstieg und Cash. 11 und 33 Basispunkte je Seite inklusive modellierter Ausführungskosten. Minutenopens sind Modellpreise ohne Füllnachweis. Keine Wiederanlage.

Im Modulordner mit python3 -m unittest prüfen. evaluate erwartet UTC-Sekunden als Schlüssel und Minutenopens als Werte. Eine Lücke sperrt die Tagesrechnung. Bei fehlenden Tagen keine Gesamtwertung. Vier synthetische Tests, bislang kein historischer Nachweis.

Nächster Schritt ist der Abgleich mit dem Forschungsregister und die Prüfung vollständiger Minutenreihen für 2022–25 sowie 2026 separat. Keine Auswahl anderer Uhrzeiten anhand der Ergebnisse. Der sechste Strang sucht weitere Ideen, dokumentiert Primärquellen und Gegenargumente und registriert vor dem Test alle Varianten und Abbruchkriterien unter #3946.
