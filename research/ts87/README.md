# TS87–89 · Momentum und gemeinsame Nominale im Dezember 2026

[Vorabregeln #3317](https://github.com/Achi1984/meridian/issues/3317) · Datenschnitt 31.12.2026 · Keine Aktivierung. Die [TS41-Regeln](https://github.com/Achi1984/meridian/pull/3260) laufen unverändert auf einem zusätzlichen historischen Ausschnitt. Die zwei Modelle sind Alternativen.

## Belegung

| Einstieg UTC | Altcoins im Vergleich | Stunden über 1.000 USDT, Original / begrenzt | Spitzenbetrag, Original / begrenzt |
|---|---:|---:|---:|
| 08.12. | 85 | 38,50 / 38,50 | 1.100 / 1.100 |
| 15.12. | 84 | 54,00 / 54,00 | 1.100 / 1.089,88 |
| 22.12. | 83 | 48,25 / 48,25 | 3.100 / 2.000 |
| 29.12. offen | 79 | 19,50 / 14,00 | 3.100 / 2.000 |

Beide Momentum-Modelle erreichen je 1.000 USDT Zielnominal mit vier gleich großen Positionen, davon je zwei long und short. Die ersten drei Wochen überschneiden sich für insgesamt **140 Stunden und 45 Minuten** mit belegten QF31-Zeiten. Das Limit von QF31 greift nur für ALGO und WLD. Mit einem zusätzlichen vollen Momentum-Konto würde die gemeinsame Grenze auch im begrenzten Modell überschritten. Der Vergleich nutzt die tatsächlich enthaltenen 39 geschlossenen Modellintervalle aus [QF31](https://github.com/Achi1984/meridian/pull/3298) vom 12.12. 19 UTC bis 30.12. 18 UTC, ohne die offene WLD-Position. Zeitintervalle enden exklusiv. Zielnominale ignorieren Kursdrift und Aufrechnung gegenläufiger Positionen. Sie messen weder Margin noch Verlust. Eine gemeinsame Handelsbilanz fehlt.

## Daten und Grenzen

- [Binance-Archive](https://data.binance.vision/?prefix=data/futures/um/monthly/klines/) und USD-M exchangeInfo vom 31.12. ergaben 948 USDT-Namen, davon 935 mit Archivverzeichnis. Für 29 inzwischen fehlende Namen endeten die Archive bis Juni 2026. Nur PERPETUAL mit möglicher Historie ab spätestens 23.09. und Lieferung frühestens am 07.12. verbleiben. Der letzte mögliche erste Kurstag für 98 Kurse ist der 22.09., der zusätzliche Tag dient der Gegenprüfung. Von 521 Kandidaten war GAIBUSDT noch PENDING_TRADING ohne Archiv und mit API-Fehler −1122. Der Platz bleibt leer. Die Vollständigkeit historischer Börsenstatus ist nicht unabhängig belegt.
- 520 Reihen aus /fapi/v1/klines liefern 62.323 Tageseröffnungen mit Trades vom 01.09. bis 29.12.2026. responses.csv enthält Prüfsummen der Antworten. Je Montag 98 Preise bis zum Open und Median des USDT-Umsatzes an den 30 abgeschlossenen Vortagen mindestens 10 Mio. BTC und ETH als Faktoren. Die 97 Tagesrenditen werden in 90 Kalibrierungs- und sieben Bewertungsbeobachtungen geteilt. Modellierter Einstieg Dienstag 00 UTC. Alle 32 ausgewählten Positionen haben einen Kurs innerhalb der Laufzeit des jeweiligen Kontrakts. Für die Schlusswoche fehlt das Ende am 05.01.2027.
- Für die 24 Beine der drei abgeschlossenen Wochen liegen 953 unterschiedliche Funding-Ereignisse aus /fapi/v1/fundingRate vor. Das Intervall beginnt nach Einstieg und schließt den Ausstieg ein. Markpreise, UTC-Zeitabweichung unter einer Minute, eindeutige Stunden und Abstände von 1, 2, 4 oder 8 Stunden geprüft. Bei BTW und INIT wechseln die Abstände. Fehlende Einzelstunden können wie ein regulärer Wechsel aussehen. Die Dezember-Monatsdatei für BTW war beim Abruf noch nicht gelistet. Der unabhängige Kalenderabgleich bleibt offen. **Keine Nettorendite ausgewiesen.** Keine rückwirkende Ersetzung der Gebühren oder Signale.

## Reproduktion

Im Ordner mit Python 3.12, pandas und NumPy nacheinander `python -m unittest`, `python replay.py`, `python overlap.py` und `python gate.py` aufrufen. Gebühren je Seite 6 Basispunkte plus 5 Basispunkte Slippage, Stress wie TS41. Erst mit vollständigen offiziellen [Funding-ZIPs](https://data.binance.vision/?prefix=data/futures/um/monthly/fundingRate/) je Symbol im Format SYMBOL-fundingRate-2026-12.zip erlaubt `python gate.py ARCHIVORDNER` eine getrennte Wochenabrechnung nach Abgleich der Raten, Zeitpunkte und Intervalle. Abweichungen stoppen die Rechnung.

Für einen frischen Marktvergleich in einer separaten Kopie mit curl in ein leeres Verzeichnis abrufen. Zuerst `python retrieve.py CACHE`, dann `python prepare.py CACHE`, danach `python normalize.py CACHE`. Die festgehaltene Symbolmenge in universe.csv und symbols.txt bleibt erhalten. Ausfälle oder nachträgliche Datenänderungen vor jeder Ergebnisverwendung aufklären.
