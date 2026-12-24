# M14.26–30 · Rotation, Ausbrüche und gemeinsames Konto

Vorabplan #2420, unabhängige Gegenrechnung #2421. Deskriptive Prüfung auf bereits untersuchten Daten von Januar 2025 bis November 2026. Keine Parameterwahl nach Ergebnis. Keine Daten aus 2027, keine Aufträge oder Betriebsänderungen.

## Reproduktion

Die USD-M-Archive mit python fetch.py in scripts/m1415 und python download.py in scripts/m1425 beziehen. Die Manifest-Prüfsummen stehen in den jeweiligen README-Dateien. Dann in scripts/m1430 ausführen.

    python replay30.py ../m1415/raw ../m1425/raw
    python weekly.py ../m1415/raw ../m1425/raw ../m1420/weeks.csv
    python protect.py ../m1415/raw
    python -m unittest discover
    python -m unittest discover -s check1430

## Auswertung

- signals.csv zeigt Ergebnisse aus 1.000 USDT je Einstieg vor Kontobegrenzung. base umfasst die bekannten 871 Long-Signale. eth verlangt steigendes ETH/BTC in den letzten 24 Stunden, rotation mindestens acht von zwölf Coins mit besserer Entwicklung als BTC, both beides. Die relative Stärke wird aus abgeschlossenen 15-Minuten-Kerzen vor dem Einstieg berechnet. Die alleinige Rotation erwirtschaftet 2025 netto 1.493,62 USDT, 2026 bis November verliert sie 473,32 USDT.
- failed ist ein eigenständiges Short-Signal. Die letzte rote Kerze überschreitet das Hoch der vorherigen 20 Kerzen und schließt darunter. Der Quoteumsatz beträgt mindestens das Doppelte des vorangegangenen 96-Kerzen-Medians. Dies misst Aktivität und erlaubt keine Aussagen über verfügbare Orderbuchtiefe. Einstieg zum nächsten Open, acht Stunden Mindestabstand je Coin, gleiche Monatsgrenzen wie M14.15. Nach vier Stunden nur bei günstigem Kurs gegenüber Einstieg und dritter Stunde auf acht Stunden verlängern. Funding vorzeichenrichtig, 7 bzw. 14 Basispunkte je Seite. Modellierte Ausführungskosten der 4.430 Shorts ergeben sich bei identischen Trades aus der Differenz zwischen Basis und Stress. Nach Funding vor diesen Kosten bleiben rund 1.099 USDT.
- weekly.csv beurteilt die Kombination montags 00 UTC für 99 vollständige Wochen anhand der vorherigen 24 Stunden. Die Wochenzuordnung und die fünf besten Wochen stammen aus der ursprünglichen Long-Referenz ohne Kontogrenze. Das Ergebnis jeder Woche dient ausschließlich der nachträglichen Bewertung.
- protect.csv vergleicht dynamische Long-Ausgänge, hälftige Realisierung nach vier Stunden bei Verlängerung und zusätzlichen Ausstieg der Restmenge am nächsten Open nach Schluss unter Einstieg. dd ist hier der Rückgang kumulierter Ergebnisse nach Einstiegszeit. Kein garantierter Stopkurs.
- accounts.csv verwendet das unveränderte Simulationsmodell aus M14.25. 5.000 USDT inklusive 1.000 USDT Reserve, vier Plätze, höchstens 1.000 USDT pro Position. Marktwert alle 15 Minuten inklusive geschätzter Schließkosten. Keine Intrabar-Liquidationen oder Mindestlotgrößen. Alle Varianten simulieren ein neues Konto. combined kombiniert base und failed, filtered_combined kombiniert both und failed. Bei gleichzeitigen Gegensignalen im selben Coin werden beide verworfen. conflicts zählt Paare. Offene Positionen werden nicht gedreht. Auswahl nach alphabetischer Reihenfolge und Korrelation der Kursrenditen, Grenze 0,8 unabhängig von Richtung.
- ex5 zieht die fünf besten ISO-Einstiegswochen der jeweiligen Variante rechnerisch ab. Keine Wiederanlage frei werdender Mittel. weak_net und weak_positive beziehen sich auf die 55 negativen Wochen der unbeschränkten Long-Referenz, corr auf die Wochenkorrelation mit dieser Referenz. weekly_accounts.csv ermöglicht zusätzlich den Vergleich mit den Verlustwochen des begrenzten Kontos.

## Entscheidung

Kein getesteter Filter erhöht den Nettogewinn des Basiskontos. Die Short-Strategie hat trotz negativer Wochenkorrelation keinen positiven Gesamtertrag nach Kosten. Das Basisportfolio bleibt nach Abzug der fünf besten Wochen negativ. Keine Freigabe.
