# M13.81 · Welche Mengen waren zulässig?

Stand 24.12.2026. Für keine der 41 OKX- und 131 Binance-Positionen aus M13.80 konnte ich aus den geprüften öffentlichen Unterlagen alle erforderlichen Mengen- und Wertfilter für Einstieg, Teilkauf und Schlusskauf zeitgenau belegen. Das Ergebnis betrifft die Beleglage. Es sagt nichts darüber aus, ob eine konkrete Order abgelehnt worden wäre.

## Zwei Fälle aus dem Bestand

- **RAVEUSDT bei OKX.** [OKX meldete am 16.04.2026](https://www.okx.com/en-au/help/okx-to-adjust-the-minimum-order-quantities-of-raveusdt-perpetual) für den 17.04.2026 zwischen 06 und 10 Uhr UTC eine Umstellung von Mindestmenge und Schrittweite von einem Kontrakt (10 RAVE) auf 0,01 Kontrakte (0,1 RAVE). Der alte Wert passt zum [beobachteten Raster](../ok80/pre.csv) am 22.12.2025. Die Mitteilung lässt offen, seit wann er galt. Sie dient ausschließlich zur nachträglichen Plausibilitätsprüfung und ist als Signalquelle im Dezember 2025 ausgeschlossen.
- **FIGHTUSDT bei Binance.** Die [Einführungsmitteilung](https://www.binance.com/en/support/announcement/detail/3edd59bc38c147259945b634a1d2c039) nennt 1 FIGHT Mindestmenge und 5 USDT Mindestwert. Der Mengenschritt und die Behandlung einer konkreten Schlussorder bleiben gesondert zu prüfen. [Binance dokumentierte 2021](https://www.binance.com/en/support/announcement/detail/1d762daf60dd417f9d8a05d44b06a25c) eine Ausnahme für Reduce-only beim Mindestwert. Daher ist der Betrag von 5 USDT im Modell eine Stressannahme. Die Simulation weist kleinere Schlusskäufe separat aus.

## Reproduzierbare Prüfung

Die [Binance-API](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data) führt bei exchangeInfo die Felder minQty und stepSize getrennt. Ein aktueller Abruf rekonstruiert keine frühere Order. [Tardis](https://docs.tardis.dev/api/instruments-metadata-api) bietet eine Änderungshistorie für amountIncrement und minTradeAmount an, nennt mögliche Lücken und verlangt für diese Märkte ein kostenpflichtiges Abo. Keine Daten daraus verwendet.

Für einen belastbaren Nachweis sind archivierte Originalantworten mit Markt, Instrumentenkennung, Gültigkeitsintervall in UTC, Kontraktwert, Mindestmenge, Schrittweite, Wertgrenze und gültigen Ausnahmen je Ordertyp und Positionsmodus erforderlich. Jeden Ausführungszeitpunkt einzeln prüfen. Bei unklarer Gültigkeit bleibt die Freigabe gesperrt. Die [OKX-Quellen](../ok80/rules.csv) und [Binance-Quellen](../ok80/bin_rules.csv) bleiben unverändert.
