# M14.05 · Unabhängige Validierung vorbereiten

**Kein Start, keine Freigabe.** Die Historie bis 30.11.2026 und sämtliche bereits eingesehenen Dezemberdaten bis einschließlich 24.12. bleiben außerhalb der Prüfung. 2027 ist gesperrt. Selbst ein vollständig abgeglichener Datensatz würde nur die technische Buchführung prüfen.

## Zeitfenster und Stichprobe

Das technische Fenster umfasst 25.–31.12.2026 UTC. Ein D7-Einstieg um 00 Uhr benötigt 120 vollständige Folgestunden und einen strikt früheren Quote innerhalb des Fensters. Damit bleibt nur der 26.12. als rechnerischer Einstiegstag. Die Listing- und Signalhistorie kann sich zudem mit bereits bekannten Daten überschneiden. Ein belastbarer unabhängiger Wirksamkeitstest ist so ausgeschlossen. Es wird kein Termin eingerichtet.

Die Referenz bleibt der unveränderte Mix M13.85, je 500 USDT Modellkapital auf OKX und Binance. M14.03 und M14.04 sind explorative Einzelrechnungen. Eine spätere unabhängige Prüfung erfordert ein gesondert zugelassenes unberührtes Fenster, vorab protokollierte Strategieversion, ein vollständiges Kandidatenregister einschließlich Ablehnungen und eine vorab begründete Stichprobengröße. Die Referenz und jede Alternative müssen dieselben Zeitpunkte, Instrumente und Kostenquellen erhalten. Vor Öffnung der Ergebnisse sind Prüfgröße, Kostenstress, Fehlerniveau und Korrektur der Testfamilie festzulegen. Kein Nachjustieren am Prüfbestand.

## Technische Qualitätskontrolle

[validate14.py](validate14.py) nimmt vier getrennte Listen im Speicher an. Keine Verbindung zu Handelskonten. Alle Zeiten als ISO-UTC mit Z, alle Geld- und Mengenwerte als Dezimalzeichenketten, Mengen in Basiswerten nach dokumentierter Kontraktumrechnung. Das Feld id verbindet jedes Ereignis mit genau einem geplanten Trade. Das Format lautet `M13.85-MIX-500x2/{venue}/{coin}/{YYYY-MM-DD}`.

1. **signals** enthält id, venue, coin, entry und qty aus einem vorab eingefrorenen Manifest.
2. **fills** enthält id, eindeutiges event, time, side, qty, price und fee. Für den einzelnen Short-Einstieg gelten sell, exakt die geplante Menge zum besten Gebot, quote strikt vorher und höchstens eine Sekunde alt, bid, ask und ausreichendes bid_qty. Rückkäufe per buy müssen die Position vollständig schließen. Mehrstufige Einstiege sind von dieser engen Prüfung ausgeschlossen.
3. **settlements** enthält id, eindeutiges event, time, mark, rate und cash. Positive Raten bedeuten hier einen Zufluss zum Short. Zeitgleiche Zahlungen werden vor dem Rückkauf auf die offene Menge gerechnet. Gebühren sind positive Abzüge, Erstattungen negativ.
4. **accounts** enthält je id eine unabhängige Abrechnung mit ganzzahligem count der Zahlungen, fees, funding und net. Toleranz je Abgleich 0,000001 USDT.

Unbekannte IDs, fehlende Gegenbuchungen und Abweichungen sperren die Prüfung. Vollständigkeit des ursprünglichen Manifests, Herkunft der Daten, Kontodeckung, historische Handelsfilter und echte Ausführbarkeit müssen separat belegt werden. Eine erfolgreiche Prüfung gibt immer approved=False zurück. Getestet wurden ausschließlich synthetische Fälle in [test_validate14.py](test_validate14.py).
