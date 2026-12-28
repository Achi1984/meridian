# ECO81–85 · 28.12.2026 · Morgenabgleich

Python ab 3.11 im entpackten privaten Prüfarchiv. Keine API-Aufrufe, keine Änderungen an laufenden Systemen. Der GitHub-Zweig enthält nur Prüfcode. Das Paket enthält die Eingaben und Vorgängermodule.

    sha256sum --quiet -c pins85.txt
    (cd end80 && python -B -m unittest)
    (cd end85 && python -B -m unittest)
    python -B end85/morning.py | cmp - results85.json

ECO81 prüft die zentrale Momentaufnahme auf Kontenwechsel, Zeitgrenze, Kapital und Nettoabweichungen zum geprüften Vortag. Der Prüfstand ist absichtlich an diesen Übergang gebunden. Andere Abschlüsse erfordern neue Journalbelege.

ECO82 rekonstruiert zwei Maker-Ausstiege aus den alten Beständen und den Ereignissen aus v12-maker108 bis e2f2bc2862558d5ae5978aff71c2a84900be0f89. Nettoänderung gegen die letzte Bewertung und realisierte Gewinne separat prüfen. Die vier MR-Auszüge enthalten nur kontorelevante Felder.

ECO83 prüft bei ALGO 240 den Status gegen die bisherige Abrechnung. Die vier früheren Aufzeichnungen bleiben ohne bestätigte Ausführung. ECO84 vergleicht bei WLD Signalbeobachtung, Modellzeit und Eingang. Die Bewertung umfasst Gebühren und bereits im Ausführungspreis enthaltene Slippage.

ECO85 prüft Cubrik-Demobestand und offene Bewertung getrennt. Der erste Abruf weicht um 0,01098 USD ab und dient als Negativtest. Nur der stimmige Folgeabruf geht in die Bewertung ein. Goldanteil nach den zwei Instrumenten XAU/USD und XAU/USDT in Demo-Kontowährung. XAUT bleibt getrennt.

Entwicklungsgrenze 30.11.2026. Nur bestehende Betriebsereignisse im Dezember. Keine Freigabe, keine Strategievarianten und keine Verwendung von Beobachtungsdaten 2027. M19.183 bleibt eingefroren.
