# M20.71–75 · Korrelationsdaten

Vorabplan [#2935](https://github.com/Achi1984/meridian/issues/2935). Das Modul liefert ausschließlich eine Risikokennzahl. Die Positionsvergabe erfolgt im gemeinsamen Modell.

Für einen Einstieg am UTC-Kalendertag D verwendet die Rechnung die Schlusskurse der letzten 64 abgeschlossenen Tage, von D−64 bis einschließlich D−1. Daraus entstehen je Instrument 63 einfache Tagesrenditen. Die Pearson-Korrelation zwischen ALGO und dem betreffenden Long steht für alle Einstiege am selben Tag fest. Bei fehlenden Kursen oder konstanter Rendite lautet das Ergebnis unbekannt. Die Grenze 0,8 stammt aus dem Vorabplan. Spotkurse dienen als Indikator für gemeinsame Kursbewegungen. Perpetual-Preise und tatsächliche Ausführungszeitpunkte können abweichen.

## Quellen

366 lokale Binance-Spot-Monatsarchive für ALGO, ADA, DOGE, ETH, SOL und XRP, jeweils gegen USDT, November 2021 bis November 2026. Nur der Schluss der Kerze 23:45–24:00 UTC geht ein. Verlangt werden positiver Schlusskurs, positives Handelsvolumen, reguläres Kerzenende und eine passende SHA-256-Prüfsumme. Millisekunden und Mikrosekunden sind unterstützt. Kein Ergänzen fehlender Kurse.

Die Dateien liegen unter m194/cache (ALGO), m19205 (übrige Symbole bis Ende 2023), m193/cache (ETH ab 2024) und m195transfer/cache (übrige Symbole ab 2024). Die SHA-256-Summe der alphabetisch sortierten UTF-8-Zeilen aus ZIP-Dateiname, Leerzeichen, SHA-256 des ZIPs und LF beträgt b81d1868cacc038e9018df7c584a6ed91d4eba9ff446ecbe10c650fd5b440241.

## Nachrechnung

Im Modulordner `python -m unittest test_corr` und `python corr.py /tmp` mit dem Archivverzeichnis als Argument ausführen. Die folgenden Zahlen umfassen alle Kalendertage der zwei Prüfzeiträume 29.01.2022–31.12.2023 sowie 29.01.2024–30.11.2026. Sie zählen keine Trades.

| Gegen ALGO | Tage | Unbekannt | Korrelation ≥ 0,8 |
|---|---:|---:|---:|
| ADA | 1.739 | 0 | 717 |
| DOGE | 1.739 | 0 | 475 |
| ETH | 1.739 | 0 | 528 |
| SOL | 1.739 | 0 | 503 |
| XRP | 1.739 | 0 | 468 |

Eine separate Rechnung mit UTC-Datumswerten und explizit zentrierten Renditen ergab für die 8.695 Paar-Tage maximal 4,45 × 10⁻¹⁶ absolute Abweichung.
