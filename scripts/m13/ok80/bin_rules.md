# M13.76 · Binance USDⓈ-M

Die [Veröffentlichungen je Symbol](bin_rules.csv) dokumentieren die angekündigten Handelsparameter zur Einführung. Eine spätere Änderung oder rückwirkende Bearbeitung der Mitteilung ist möglich. Der Datensatz umfasst 118 von 131 Kontrakten, davon drei ausdrücklich als Vorabmarkt gekennzeichnet und einen Index. 14 Meldungen belegen neben dem Preisschritt auch eine Mindestmenge und den anfänglichen Mindestwert von 5 USDT. Leere Felder bleiben ungeklärt. Die Mindestmenge kann sich vom Mengenschritt unterscheiden.

[Binance erklärte zum 24.02.2021](https://www.binance.com/en/support/announcement/detail/1d762daf60dd417f9d8a05d44b06a25c), dass der 5-USDT-Mindestwert für Reduce-only-Orders entfällt und sich die Schwellen ohne Ankündigung ändern können. Die [Auftragsdokumentation](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/trade) beschreibt die Prüfung dieses Flags. Daraus ergibt sich weder eine Befreiung von sämtlichen Mengenfiltern noch eine pauschale Ablehnung sämtlicher Rückkäufe unter 5 USDT. Historische Filterstände pro Orderart und Abrechnungszeitpunkt sind nicht vollständig belegt.

## Historische Annäherung

[grid80.py](grid80.py) liest die [öffentlichen Minutenarchive](https://data.binance.vision/?prefix=data/futures/um/daily/klines/) des letzten vollständigen UTC-Tages vor dem Einstieg. Der größte gemeinsame Teiler dezimal skalierter OHLC-Preise und jener aus Basisumsätzen und Taker-Kaufmengen liefern zwei beobachtete Raster. Die Berechnung wird separat für die letzten 60 Minuten wiederholt. Beide Fenster benötigen mindestens zehn verschiedene positive Beobachtungen je Raster. Das Ergebnis ist ein Modellwert. Ein gemeinsamer Teiler aggregierter Umsätze kann größer als der wahre Schritt sein. Ein Wechsel innerhalb des Zeitfensters kann mehrere Raster vermischen.

- 130 Kontrakte liefern übereinstimmende Stunden- und Tagesraster. NAORIS bleibt wegen zu weniger unterschiedlicher Beobachtungen offen.
- Bei 115 der 117 vergleichbaren Kontrakte stimmt der angekündigte Preisschritt mit dem beobachteten Tagesraster überein. DODOX und ALL weichen ab. Alle 14 dokumentierten Mindestmengen sind numerisch gleich dem beobachteten Mengenraster. Dies belegt die historischen Orderfilter nicht.
- [ALLUSDT](https://www.binance.com/en/support/announcement/detail/743a662924474669ba16c368722b3c64) bildet einen zusammengesetzten Index ab. Der Eintrag bleibt zur Vergleichbarkeit in der eingefrorenen Stichprobe und gehört bei künftigen reinen Altcoin-Studien separat ausgewiesen.

Für eine Freigabe wären insbesondere zeitgenaue Nachweise für PRICE_FILTER, LOT_SIZE, MARKET_LOT_SIZE, MIN_NOTIONAL und die im jeweiligen Positionsmodus tatsächlich erlaubten Reduzierungsoptionen nötig.
