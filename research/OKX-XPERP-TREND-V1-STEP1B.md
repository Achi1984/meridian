# OKX X-Perps · Schritt 1b: Langsamer Trend statt Intraday

Stand 01.01.2027. Christoph wünscht einen anderen Weg mit besseren Aussichten. **Vorschlag, keine neue Rechnung, keine Freigabe.** Nur Paper/Demo. Die [Options-Idee](OKX-XPERP-INTRADAY-V1-STEP1.md) ist zurückgestellt, nicht getestet.

## Warum der Wechsel

#1504 testete denselben BTC-Trendfilter mit zwei Haltedauern und denselben Kosten. Die Intraday-Variante verlor in allen drei Zeiträumen, die langsame gewann in allen drei. #1507 übertrug die Regel unverändert auf ETH.

Netto in USDT, 1.000 Startkapital, 100 Nominal je Einstieg, inklusive Gebühren, Spread, Slippage und Funding:

| Regel | 2020–22 | 2023–Juni 2026 | Juli–Okt. 2026 |
|---|---:|---:|---:|
| BTC intraday (#1504) | −132,88 | −122,25 | −9,71 |
| BTC langsam (#1504) | +233,10 | +135,27 | +10,35 |
| ETH langsam (#1507, ab März 2020) | +164,66 | +146,78 | +17,21 |

Durchgehend März 2020 bis Okt. 2026 (#1507):

| | Netto | Abschlüsse | Größter Rückgang | Netto ohne besten Trade | Halten, Netto / Rückgang |
|---|---:|---:|---:|---:|---:|
| BTC | +382,65 | 91 | 9,41 % | +131,42 | +367,16 / 43,63 % |
| ETH | +332,59 | 86 | 13,76 % | +120,59 | +126,62 / 70,14 % |

## Regel (unverändert aus #1504)

- Einmal täglich 00:10 UTC auf abgeschlossenen Tageskerzen.
- Long: Schluss über SMA50 und SMA50 höher als vor zehn Tagen. Short: beides umgekehrt. Sonst keine Position.
- Ausstieg, wenn die Bedingung endet.
- Die einfache Regel, nicht die Varianten aus #1505 und #1506. Dort wurden bis zu 512 Kombinationen verglichen.

## Was dagegen spricht

1. **Kein unabhängiger Beleg.** Alle Zeiträume sind bekannt, BTC und ETH laufen oft gleich.
2. **Wenige große Gewinner.** Ohne den besten Trade bleibt rund ein Drittel. Juli bis Oktober 2026 wird BTC dann negativ (−14,22).
3. **Schwächere Jahre.** BTC 2022 −14,96 und 2025 −4,34 (#1505).
4. **Shorts tragen wenig bei:** BTC +25,36, ETH +29,86.
5. **Verwandte Regel schwächelt.** D2 (Donchian 20/10) läuft bereits auf OKX-Demo und steht im Vorwärtstest leicht im Minus. Beide Trendregeln können gleichzeitig verlieren.
6. **Kein Scalping.** Im Schnitt rund 14 Abschlüsse je Coin und Jahr, lange Pausen.

## Vorschlag

- **Schritt 2:** Regel, Kosten und Abbruchkriterien für X-Perps festschreiben. Die Vorgabe „mind. 200 Trades“ passt nicht zu dieser Häufigkeit und braucht eine Entscheidung von Christoph.
- **Schritt 3:** Einmalige Auswertung ab 21.11.2026. #1504 hat die Regel für diesen Zeitraum eingefroren. Sechs Wochen sind nur eine Plausibilitätsprüfung.
- **Schritt 4, nur nach Freigabe:** Demo-Vorwärtstest. Ein täglicher Lauf genügt, die Order-Anbindung von `d2_okx_demo_executor.py` ist eine mögliche Basis. Kein VPS nötig. Konto und Positionen getrennt von D2, da beide BTC und ETH handeln.
