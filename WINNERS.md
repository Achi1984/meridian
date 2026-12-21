# V12.120 · Zentraler Winners Filter

0 von 32 Varianten bestehen. [Einzelurteile](verdicts.csv) · [Bestanden](winners.csv) · [Referenz](benchmark.csv)

Passiver Long-Korb nach Kosten -809.85 USDT, maximaler Rückgang 82.18 %. Monatlicher Kauf der am Monatsanfang verfügbaren jungen Top-50-Perpetuals, Verkauf zum letzten Schluss. Gleichgewichtet mit höchstens 20 % pro Coin und 60 % insgesamt bei Einstieg. Der Rest bleibt in USDT. Das ist ein monatlich erneuerter Haltevergleich, kein statischer Spot-Index. 0,07 % je Seite und historisches Funding, bei 3 fehlenden Zahlungen nur diagnostisch mit null gerechnet.

Beide Pfade starten mit 1.000 USDT. Tagesendwerte in UTC enthalten Ausstiegskosten. Der tägliche maximale Rückgang weicht von der Messung alle 15 Minuten in summary.csv ab.

1. Beide t-Werte für Tagesrendite gegen Cash und Differenz zur Referenz müssen die Schwelle übertreffen. Newey-West mit sieben Verzögerungen und einseitiger Bonferroni-Korrektur ab t > 3 ergibt für 32 Versuche 3.9316. Die Normalapproximation ist diagnostisch. Frühere Versuche erhöhen die erforderliche Hürde zusätzlich. Leere t-Werte bedeuten zu wenig Streuung.
2. Nettoergebnis positiv und höher als beim passiven Korb.
3. Kleinerer maximaler Rückgang als beim Korb.
4. Unabhängige erfolgreiche Prüfung dieser Version und bestätigte Risikoprüfung. Zusätzlich müssen vollständige Kosten, das gesamte Versuchsregister, mindestens 90 unberührte Tage und mindestens 28 Vorwärtstesttage mit positivem Gesamtergebnis belegt sein.

Der 24-Monats-Zeitraum wurde bereits ausgewertet. Das Skript vergibt dafür keine Freigabe und nimmt keine Prüfnachweise aus Ergebnisdateien entgegen. Ein neuer Prüfzeitraum erfordert separat verifizierte Nachweise je Version. Keine Verbindung zu laufenden Konten.

| Ablehnungsgrund | Anzahl |
|---|---:|
| cash_t | 32 |
| excess_t | 32 |
| net | 23 |
| drawdown | 2 |
| cost_data | 32 |
| unseen | 32 |
| registry | 32 |
| verifier | 32 |
| forward | 32 |
| risk | 32 |
