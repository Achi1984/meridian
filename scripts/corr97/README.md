# V12.97 · Eigenes Korrelationsportfolio

Die fünf Coins verloren in allen 15 Jahresvarianten auf Binance. Die konfigurierte Variante verlor dort 308,10 USDT. Das Konto dient ausschließlich der unabhängigen Prüfung. Der breitere Maker-Test ist ein anderer Versuch. [Jahresvergleich](../lab102/RESULTS.md)

[Kontostand](https://github.com/Achi1984/meridian/blob/v12-corr-5000/state.json) · [Läufe](https://github.com/Achi1984/meridian/actions/workflows/corr-5000.yml)

Ab 21.12.2026 um 16:45 Uhr Wien verwendet die Simulation bestätigte OKX-Viertelstunden. Der erste mögliche Einstieg wird nach Bestätigung der ab 16:45 laufenden Kerze verbucht. Die geplanten Abrufe liegen bei Minute 03, 18, 33 und 48.

- Eigene 5.000 virtuelle USDT für ALGO, ICP, ENA, LTC und ETC. Je Coin höchstens eine Long-Position mit maximal 1.000 USDT Nominalwert und 480 Minuten Haltedauer ohne vorzeitigen Stop.
- Einstiege folgen der bestehenden Reversal-Regel am nächsten simulierten Eröffnungskurs. Bei gleichzeitigen Signalen entscheidet das relative Volumen, bei Gleichstand der Coin-Name. Ab einer positiven Pearson-Korrelation von 0,75 zu einem bereits gehaltenen Coin oder bei undefinierter Korrelation wird der Einstieg verworfen. Grundlage sind 96 abgeschlossene Viertelstundenrenditen.
- Taker-Modell mit 0,07 % je Seite einschließlich angenommener Slippage. Funding zu realisierten Raten nach Einstieg bis einschließlich Ausstieg mit dem Eröffnungskurs als Näherung. Die Stressrechnung verdoppelt Handelskosten bei denselben Ausführungen. Mindestkontraktgrößen und Teilfüllungen bleiben unberücksichtigt.
- Keine Börsenaufträge oder Live-Schlüssel. Der Zweig v12-corr-5000 speichert state.json und bei Ereignissen die Dateien unter events. Frühere Simulationserträge werden nicht übernommen. Vergleiche mit dem älteren Portfolio benötigen einen gemeinsamen Beobachtungszeitraum.

STOP im Kontozweig sperrt die Veröffentlichung. Bei Lücken oder Änderungen der zuletzt geprüften Kurse und Fundingraten bleibt der bestätigte Stand erhalten. Den fehlerhaften Zeitraum vor dem Wiederanlauf prüfen. Der nächste erfolgreiche Lauf verarbeitet die noch offenen Kerzen ohne Zurücksetzen des Kontos.

Nach einem Ausfall, der mit Vorlauf mehr als 58 Tage erfordert, oder bei geändertem Funding-Raster ist eine gesonderte Rekonstruktion erforderlich. Ein verspäteter Fundingwert blockiert die Veröffentlichung bis er verfügbar ist.
