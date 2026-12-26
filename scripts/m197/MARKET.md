# M19.61–63 · Marktumfeld bei der Entscheidung nach vier Stunden

Bei allen 123 ALGO-Rohsignalen dient der erste mögliche Einstieg t als Zeitanker. Die Prüfung findet auch nach verzögertem Einstieg bei t + 240 Minuten statt. Die Renditen der Binance-USDT-Perpetuals messen die Änderung vom Schluss direkt vor t bis zum Schluss der letzten abgeschlossenen Viertelstunde bei t + 240. Die verwendeten Kerzen öffnen bei t − 15 und t + 225 Minuten. Renditen und Käuferanteile sind Bruchteile. Der frühestmögliche Modellverkauf am nächsten Open unterstellt sofort verfügbare Abschlussdaten.

| Zusatzbedingung | Erfüllt von 123 |
|---|---:|
| BTC und ETH jeweils im Plus | 57 |
| ALGO-Käuferanteil am Perpetual über 50 % | 65 |
| ALGO-Käuferanteil am Spotmarkt über 50 % | 66 |
| Mindestens drei von fünf Vergleichswerten im Plus | 69 |
| ALGO stärker als der Median der fünf Vergleichswerte | 64 |

Diese Häufigkeiten zählen jedes Rohsignal unabhängig von Kontobelegung und den Bedingungen der Verlängerung. Die fünf Vergleichswerte ADA, ATOM, AVAX, DOT und SOL stammen aus M19.45. Sie bilden nur einen Ausschnitt des Markts. Ihre feste Auswahl kann die Ergebnisse durch Überlebensverzerrung beeinflussen.

Der Käuferanteil verwendet die Summe aggressiv gekaufter ALGO dividiert durch das gesamte ALGO-Volumen von Minute 211 bis einschließlich 240. Zusammen hatten alle 30-Minuten-Fenster jeweils positiven Umsatz. Von je 3.690 Minutenbeobachtungen waren 99 am Spotmarkt und eine am Perpetual umsatzlos. Alle diese Werte entsprachen vollständigen Archivkerzen ohne Trades. Überlappende Fenster können dieselbe Minute enthalten.

## Reproduktion

Mit den Archiven aus [M19.45](../m195/relative/README.md) unter /tmp/m195relative sowie den [M19.51-Daten](../m196/FLOW.md) unter /tmp/m194 in diesem Verzeichnis ausführen. Die Prüfung umfasst 360 Viertelstundenarchive aus 45 Perioden pro Markt, deren Binance-Prüfsummen und den gemeinsamen SHA-256-Wert im Modul. Für die Minutenreihen gelten die Prüfsummen von M19.29.

```sh
python -B market.py
python -B -m unittest test_market -q
```
