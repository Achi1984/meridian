# Meridian V12.115–120 · Junge Altcoins

[Beide Paperläufe](https://github.com/Achi1984/meridian/actions/workflows/young120.yml) · [V12.115 fest](https://github.com/Achi1984/meridian/blob/v12-young-fixed/Dashboard.md) · [V12.116 adaptiv](https://github.com/Achi1984/meridian/blob/v12-young-adaptive/Dashboard.md) · [PR 2204](https://github.com/Achi1984/meridian/pull/2204)

## Entscheidung vom 21. Dezember 2026

Beide Paperkonten dienen der unabhängigen Vorwärtsmessung mit je 1.000 USDT. Es gibt keine Freigabe für Echtgeld. Das Signal sucht nach einer starken Aufwärtsbewegung und einer anschließenden schwachen Viertelstundenkerze mit erhöhtem Volumen. Eine spiegelbildliche Long-Position kauft damit in eine Schwäche hinein. Ein eigenständiges Long-Trendmodell würde eine andere Frage testen.

| Version | Funktion | Ergebnis |
|---|---|---|
| 115 | Short mit 480 Minuten ab Signal, ohne Einzelstopp | −9,75 USDT mit Kontoschutz |
| 116 | Short mit zusätzlichem ATR-Stopp und risikobasierter Größe | +38,12 USDT mit Kontoschutz, −46,00 bei doppelten Handelskosten |
| 117 | Dynamisches Funding | Beide Vergleichskonten schneiden bei Anwendung des Filters schlechter ab. Deshalb wird seine Entscheidung nur protokolliert. |
| 118 | [Marktphase](barometer.md) und [Stimmung](sentiment.md) | Frühere Altcoin-Hochs in allen drei Fenstern. Kein robustes Signal für einen Wechsel auf Long. |
| 119 | Gemeinsame Risikoregeln je Konto | Alle 16 Varianten mit Kontoschutz erreichten irgendwann den dauerhaften Stopp vom Hoch. |
| 120 | [Winners Filter](WINNERS.md) | Keine der [32 Varianten](matrix.md) qualifiziert. |

Die beste Variante mit Kontoschutz war der feste Short nur in Bärenphasen. Aus +100,99 USDT werden ohne die drei besten Abschlüsse −106,40. Auch Gewinne vor einem Kontostopp können einen hohen Rückgang vom zwischenzeitlichen Hoch verdecken.

## Abgrenzung zum Betrieb

Die neuen Konten verwenden denselben Code für die Risikoprüfung mit getrennten Kontoständen, Tagesgrenzen und Sperren. Kein gemeinsames Risikolimit über alle Meridian-Konten. Die feste Kontrollvariante weicht vom Einzelstopp auf Bild 8 ab. Die Sperre greift bei 15-Minuten-Schlüssen, Verluste können darüber hinausgehen. STOP-Dateien verhindern eine Ausführung des Workflows einschließlich der Abrechnung, sie verkaufen keine Position. Vor Wiederaufnahme müssen alle offenen Positionen rekonstruierbar sein.

Die monatliche Auswahl beruht auf dem historischen CoinMarketCap-Korb vor Monatsbeginn. Im Dezember qualifiziert sich NIGHT nach dem Aufnahmedatum vom 8. Dezember 2025 zum Stichtag 1. Dezember 2026. Am heutigen Tag ist die Aufnahme bereits über ein Jahr her. Das Konto behält die Monatsregel der Studie bei.

OKX-Paper nutzt beobachtete Orderbücher, Handelsdaten, Stückelung und abgeschlossene Viertelstunden für die Abrechnung. Historische Binance-Kerzen verwenden ein vereinfachtes Maker-Modell und bei Zeitausstieg den nächsten Eröffnungskurs. Die Ergebnisse sind keine Prognose der tatsächlichen Fills. Die 24 Monate wurden schon in V12.114 untersucht.

[Nettozahlen](summary.csv) · [Phasen](phases.csv) · [Abdeckung](coverage.csv) · [GitHub-Rechenlauf mit Tageswerten und Einzeltrades](https://github.com/Achi1984/meridian/actions/runs/50854105291) · [Quellkurse und Prüfsummen im zeitlich befristeten Artefakt](https://github.com/Achi1984/meridian/actions/runs/50853297457)

Der zusätzliche Stimmungsvergleich lässt sich mit sentiment120.py im Projektverzeichnis, PYTHONPATH wie in lab120.yml und den Argumenten daily und report120 reproduzieren. Alternative.me liefert die Stimmung für BTC, unser Altcoin-Teil misst beobachtete Kursbreite.
