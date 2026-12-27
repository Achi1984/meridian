# Gegenprüfung vom 27.12.2026

**Kein belastbarer Handelsvorteil nachgewiesen.** Nur die beiden Auditfragen, keine Modellwahl. Keine Berechnung offener Entwicklungsblöcke. Der [Vorabplan](ENTWURF.md) ist ein nicht freigegebener Vorschlag.

## RE134

[Quelle #2898](https://github.com/Achi1984/meridian/commit/c28b9ca54ccaf4058395e75e0ddfefefc7154d4d) · [Gegenrechnung](re134.py) · [acht Ergebnisse](re134.txt)

Belegt für den Vergleich gleicher durchschnittlicher Zielbindung. 950 USD ETF-Teil, 50 USD BTC-Reserve. Konstantes Ziel gleich dem nach Handelstagen gewichteten Mittel der dynamischen ETF-Ziele je Fenster und Start. Gleiche ETF-Drittel, jährliche Rücksetzung, identischer BTC-Trend, Cashzins, Gebührenmodell und Kalender. Die Fixquote wird rückblickend berechnet. Sie gleicht weder täglich schwankende Marktwerte noch Volatilität exakt an. Sie ist keine vorab handelbare Prognose.

RE134 gewinnt 0/8 Nettorenditevergleiche. Basis 2015–2019 bei 55,19 % ETF-Ziel im ETF-Teil 8,44 gegen 9,08 % p.a. Ab 2020 bis 30.11.2026 bei 55,50 % Ziel 9,59 gegen 10,88 % p.a. Gegenbefund zum Risiko im jüngeren Basisfall 10,02 statt 12,58 % maximaler Rückgang. Keine generelle Dominanz der festen Quote.

## M19.183

[Quelle #2776](https://github.com/Achi1984/meridian/blob/76be224287752ed6dc916646055039dbab9f281a/scripts/m19100/scores195.csv) · [Gegenrechnung](m19183.py) · [vier Ergebnisse](m19183.txt)

Eigenständige Rekonstruktion aus Markt-, Volumen-, OI- und Fundingdaten, ohne Strategieimporte. 1.000 USDT, ALGO M19.153 und Rotation je maximal 50 % des gedeckelten realisierten Kapitals. Rundung, Belegung, Teilausstiege und Gebühren je Pfad neu abgerechnet. Alle vier Kontosummen stimmen auf 0,000001 USDT. Rotation früh Binance USD-M, spät OKX. Kalenderjahre und Börse ändern sich gemeinsam.

Mangels belegtem ursprünglichem Zufallsprotokoll eigene Gegenprobe nur zum Timing der Rotation. Pro Jahr 10.000 zufällige Permutationen der Tagesbelegung inklusive Leertagen ab Beginn des jeweiligen Fensters, 00:15 UTC, 24 h, ohne Überschneidungen. Anzahl und Coinmix je Jahr erhalten. ALGO-Signale unverändert. NumPy PCG64 Seed 183 je Fenster, gleiche Ziehungen für beide Kostenstufen. Einseitig p = (1 + Zahl mindestens gleich guter Läufe) / 10001.

| Fenster | bp je Seite | Netto USDT | Zufallsmedian | Mindestens gleich gut |
|---|---:|---:|---:|---:|
| 29.01.22–31.12.23 | 7 | −166,60 | +28,42 | 7.872 |
| dito | 14 | −267,79 | −100,35 | 7.869 |
| 29.01.24–30.11.26 | 7 | +1.420,50 | +382,72 | 1 |
| dito | 14 | +1.244,43 | +204,01 | 1 |

Das Ergebnis stützt die Richtung der Auditbefunde. Das Verfahren erhält keine zeitliche Häufung der Signale. Die p-Werte korrigieren weder frühere Modellwahl noch Marktphasen oder Mehrfachtests. Künftige Überlegenheit und tatsächlich erzielbare Ausführung bleiben unbekannt.

## Nachvollziehbarkeit

Python 3.12, pandas 2.2.3, NumPy 2.3.5, PyArrow 25.0.1. Die archivierten Quellen sind Voraussetzung, nicht Teil dieses Belegs. RE benötigt prices.parquet, rates.csv, btc.csv, coinbase.csv mit im Skript verifizierten Hashes und scores.csv nur für den abschließenden Abgleich. M19 benötigt die ursprünglichen Ordner m19185 inkl. phase, m195relative/cache, m19170, m193, m194, m194ctx, m195/paths und m195transfer. Verwendete Beobachtungen enden spätestens am 30.11.2026. Abgrenzung und Rohdatenherkunft müssen im Archiv unabhängig prüfbar werden.

```sh
sha256sum -c SHA256SUMS
python re134.py "$RE_DATA"
python m19183.py "$M19_DATA"
```
