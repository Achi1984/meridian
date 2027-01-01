# OKX X-Perps V1 · Schritt 3: Langsamer Trend, 21.11. bis 31.12.2026

Ein Lauf am 01.01.2027 mit dem vorher committeten Code `4ad4f91b`. Regeln: [Vorregistrierung](../OKX-XPERP-V1-STEP2-PREREGISTRATION.md). Werte und Prüfsummen: [result.json](result.json).

**Technisch plausibel, kein Nachweis für Profitabilität.** Das Signal stand an allen 41 Tagen auf Short. Es gab nur einen Einstieg je Coin, keinen Wechsel und keinen regulären Ausstieg.

| 1.000 USD Modellkonto, 0,5x | Netto USD | größter Rückgang |
|---|---:|---:|
| Basis, 16 bp je Seite | +45,44 | 9,59 % |
| Stress, 32 bp je Seite | +43,91 | 9,60 % |

| Basis je Coin | Einstieg 21.11. | Kurs 31.12. | Netto USD | davon Funding |
|---|---:|---:|---:|---:|
| BTC short | 58.969,90 | 49.360,30 | +41,16 | +1,15 |
| ETH short | 1.624,82 | 1.599,00 | +4,28 | +1,10 |

- 91 % des Gewinns stammen aus einem einzigen BTC-Short in einem fallenden Markt.
- Beide Positionen sind am Ende offen und zum Schlusskurs bewertet, Ausstiegskosten abgezogen.
- Nicht geprüft: Drehungen, Ausstiege im Markt, Seitwärtsphasen, echte Fills auf OKX X-Perps. Binance diente als Ersatz.
- Dass #1504 im November 2026 einen Abwärtstrend meldete, war beim Festlegen bekannt. Der Zeitraum ist deshalb nur eingeschränkt unabhängig.

**Korrektur nach Codex-Review.** Der Rückgang zählte ein neues Hoch erst ab der nächsten Kerze, entgegen der Vorregistrierung. Außerdem fehlten die Ausstiegskosten am Ende im Rückgang. Beides behoben und mit denselben Daten wiederholt: alle Werte einschließlich Rückgang unverändert. Keine Regel- oder Parameteränderung.

Codex prüfte den Code, hatte aber keine Rohdaten. Eine unabhängige Nachrechnung der Ergebnisse steht noch aus. Schritt 4 startet nur mit neuer Freigabe durch Christoph.

```sh
python -m unittest test_step3
python step3.py result.json
```
