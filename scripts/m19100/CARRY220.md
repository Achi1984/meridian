# M19.216–220 · Funding mit wöchentlichem Positionswechsel

**Kein Kandidat für die Übernahme.** Alle 16 Läufe verloren vor und nach Entnahme der fünf besten Ausstiegswochen Geld. Der Filter ersparte Handelskosten. Selbst mit 7 Basispunkten je Seite blieben die Einnahmen aus Funding unter den Gebühren.

| Markt | Zeitraum | bp | Wochen mit Filter / alle | Funding mit Filter | Gebühren mit Filter | Netto mit Filter | Ex5 mit Filter | Realisierter DD | Netto ohne Filter |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BTC | 2022–23 | 7 | 83 / 99 | 49,95 | 112,36 | −62,47 | −62,78 | 6,29 % | −80,37 |
| BTC | 2022–23 | 14 | 83 / 99 | 46,76 | 212,27 | −165,52 | −159,74 | 16,55 % | −199,59 |
| ETH | 2022–23 | 7 | 78 / 99 | 42,07 | 105,31 | −63,46 | −64,54 | 6,42 % | −92,72 |
| ETH | 2022–23 | 14 | 78 / 99 | 39,29 | 199,64 | −160,52 | −155,44 | 16,05 % | −210,27 |
| BTC | 2024–26 | 7 | 126 / 148 | 93,05 | 171,56 | −78,60 | −91,41 | 8,90 % | −104,61 |
| BTC | 2024–26 | 14 | 126 / 148 | 87,66 | 315,34 | −227,77 | −233,30 | 22,78 % | −272,47 |
| ETH | 2024–26 | 7 | 116 / 148 | 92,65 | 159,59 | −67,42 | −80,80 | 7,79 % | −105,23 |
| ETH | 2024–26 | 14 | 116 / 148 | 87,93 | 295,24 | −207,78 | −213,94 | 20,78 % | −272,81 |

Beträge in USDT. Jeder Markt und jedes Fenster beginnt separat mit 1.000 USDT. Auswertung vom 29.01.2022 bis 31.12.2023 sowie vom 29.01.2024 bis 30.11.2026 einschließlich. Die Wochenzahlen beziehen sich auf abgeschlossene Geschäfte. Ex5 entfernt genau fünf Wochen mit dem höchsten Nettoergebnis je Lauf. Bei durchweg negativen Ergebnissen fallen so die kleinsten Verluste weg. Der Drawdown erfasst realisiertes Kapital nach jeder Glattstellung.

## Regeln und Abrechnung

Montag 00:15 UTC werden Spot gekauft und derselbe USDT-Nominalwert als Perpetual verkauft, wenn die Funding-Rate von Montag 00:00 UTC strikt positiv ist. Die Kontrolle eröffnet jede vollständige Woche. Nach sieben Tagen werden beide Positionen vor einer möglichen Neueröffnung vollständig geschlossen. Auch bei unmittelbarer Neueröffnung fallen alle Gebühren an. Keine Teilwochen, Hebelerhöhung oder Parameteroptimierung.

Jedes Bein erhält die Hälfte des kleineren Betrags aus realisiertem Kapital und 1.000 USDT, dividiert durch eins plus Gebührensatz. Die Gebühren richten sich nach den tatsächlich modellierten Ein- und Ausstiegsumsätzen. Historische Funding-Raten im Intervall (Einstieg, Ausstieg] gelten für die konstante Short-Menge zum jeweiligen Perpetual-Open. Alle 1.794 Zeilen einschließlich der Kontroll- und Kostenvarianten enthalten jeweils 21 Abrechnungen. Der nächste Montag um 00:00 zählt zur ablaufenden Woche und dient als Signal für die nächste.

Die Basis ist Perpetualpreis minus Spotpreis. Der Preisgewinn beider Beine entspricht der Short-Menge mal Basisrückgang zuzüglich der Mengendifferenz (Spot minus Short) mal Spotpreisänderung. Die Werte basis und residual in den CSV-Dateien zerlegen somit die Summe aus spot_pnl und short_pnl. Hinzu kommt Funding, abzüglich Gebühren. Die beiden Darstellungen dürfen nicht addiert werden.

## Daten und Grenzen

Die geprüften [Binance-Spotdaten](https://data.binance.vision/?prefix=data/spot/monthly/) aus panel205 und [USD-M-Archive](https://data.binance.vision/?prefix=data/futures/um/monthly/) aus external210 liefern 15-Minuten-Opens und historische Funding-Sätze. Der Open ersetzt den nicht separat beobachteten Markpreis. Die Verfügbarkeit der Rate bis 00:15 ist eine Annahme. Spreads, Ausführung beider Beine zur selben Zeit, Börsenausfälle, Losrundung und Margin-Liquidationen sind nicht im Detail simuliert. Zwischenzeitliche Verluste können den realisierten Drawdown übersteigen. Gleicher Einstiegswert lässt ein kleines Mengenrisiko bestehen.

## Reproduktion mit lokalem Cache

```bash
python -m unittest test_carry220
python carry220.py /tmp
```

carry220.csv enthält die 16 Zusammenfassungen. carrytrades220.csv enthält UTC-Zeiten, Signal, Preise, Kapital, PnL und Gebühren je Woche. Der Zeitwächter history.guard bleibt aktiv.
