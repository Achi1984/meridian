# Meridian · Robustheitsprüfung

Historische Simulationen in USDT. Je Regel und Markt 1.000 USDT, keine Übernahme historischer Gewinne.

## V12.151 und V12.155 · ALGO

Binance USD-M bis einschließlich 30.11.2026 UTC. Die Zeiträume überlappen. Ohne 3 entfernt bis zu drei größte abgeschlossene Nettogewinner bei identischen Stückzahlen. Neu gewichtet passt die späteren Größen an das verbleibende Kapital an. Keine Ersatztrades.

| Tage | Schwelle | Zu | Netto | Stress | Max. DD % | Ohne 3 | Stress ohne 3 | Neu gewichtet |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 90 | 0.5 % | 142 | +52,73 | -145,49 | 22.37 | -278,58 | -472,40 | -260,41 |
| 90 | 1.0 % | 100 | +155,80 | +15,90 | 15.29 | -176,37 | -311,85 | -180,40 |
| 90 | 1.5 % | 62 | +99,19 | +12,79 | 17.46 | -134,86 | -217,04 | -135,29 |
| 90 | 2.0 % | 41 | +244,63 | +187,82 | 10.88 | +25,41 | -27,16 | +16,42 |
| 180 | 0.5 % | 268 | -350,13 | -617,33 | 42.66 | -567,33 | -831,66 | -525,28 |
| 180 | 1.0 % | 177 | -225,97 | -412,91 | 35.14 | -460,44 | -644,26 | -434,59 |
| 180 | 1.5 % | 116 | -252,35 | -376,40 | 37.43 | -412,33 | -533,50 | -407,09 |
| 180 | 2.0 % | 71 | +44,89 | -44,62 | 24.65 | -141,71 | -227,44 | -152,37 |
| 365 | 0.5 % | 528 | -599,68 | -1033,90 | 63.92 | -751,95 | -1183,24 | -691,05 |
| 365 | 1.0 % | 373 | -483,03 | -823,18 | 56.24 | -646,45 | -984,08 | -614,27 |
| 365 | 1.5 % | 249 | -455,51 | -689,83 | 53.95 | -583,86 | -815,70 | -565,88 |
| 365 | 2.0 % | 155 | -310,31 | -455,09 | 49.81 | -433,79 | -576,05 | -440,21 |

## V12.154 · ALGO mit nachgezogenem Stopp

Ab 1 % Schlussgewinn gilt frühestens ab der nächsten Kerze der höhere Wert aus Kostendeckung und höchstem Schlusskurs minus zweimal ATR(14). Bei Kurslücken zählt der schlechtere Eröffnungskurs. Spätestens nach vier Stunden wird geschlossen.

| Tage | Schwelle | Stopp-Ausgänge | Netto | Δ fix | Stress | Ohne 3 | Max. DD % |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 90 | 0.5 % | 37 | -126,86 | -179,59 | -331,68 | -437,97 | 26.81 |
| 90 | 1.0 % | 29 | +123,99 | -31,80 | -26,85 | -183,51 | 18.76 |
| 90 | 1.5 % | 22 | +142,85 | +43,66 | +50,85 | -103,46 | 15.39 |
| 90 | 2.0 % | 16 | +213,34 | -31,28 | +152,23 | -36,73 | 10.24 |
| 180 | 0.5 % | 70 | -394,91 | -44,78 | -694,31 | -612,36 | 45.96 |
| 180 | 1.0 % | 52 | -180,51 | +45,47 | -391,16 | -405,17 | 37.02 |
| 180 | 1.5 % | 35 | -202,20 | +50,15 | -335,58 | -373,97 | 35.65 |
| 180 | 2.0 % | 25 | +56,59 | +11,70 | -38,72 | -160,46 | 21.72 |
| 365 | 0.5 % | 150 | -660,05 | -60,38 | -1118,47 | -802,95 | 68.93 |
| 365 | 1.0 % | 118 | -505,28 | -22,25 | -857,45 | -647,71 | 61.38 |
| 365 | 1.5 % | 84 | -428,73 | +26,77 | -682,45 | -559,78 | 53.35 |
| 365 | 2.0 % | 55 | -309,43 | +0,88 | -464,04 | -451,25 | 48.37 |

## V12.153 · Short-Portfolio

Start 21.12.2026 21:00 UTC · Daten bis 01.01.2027 19:00 UTC · 1.000 USDT, drei gleiche Startanteile.

Compound riskiert 0,5 % des jeweiligen Kontostands, der Vergleich einen festen Betrag von 5/3 USDT je Markt. Beide rechnen mit je 5 bp Gebühr und 3 bp Slippage pro Seite, einschließlich Ausstiegsreserve. Positives Funding ist eine Gutschrift. Stress verdoppelt Gebühren und Slippage bei gleicher Menge.

### Vorwärtslauf · 21.12.2026 21:00 UTC bis 01.01.2027 19:00 UTC

| Markt | Modell | Zu | Offen | Netto | Stress | Kosten | Funding |
|---|---|---:|---:|---:|---:|---:|---:|
| BTC | compound | 2 | 0 | -1.97 | -2.48 | 0.51 | +0.01 |
| BTC | fixed | 2 | 0 | -1.97 | -2.48 | 0.51 | +0.01 |
| ICP | compound | 3 | 0 | -4.83 | -5.39 | 0.56 | +0.00 |
| ICP | fixed | 3 | 0 | -4.86 | -5.42 | 0.56 | +0.00 |
| ETC | compound | 5 | 0 | -7.41 | -9.00 | 1.59 | +0.01 |
| ETC | fixed | 5 | 0 | -7.48 | -9.09 | 1.61 | +0.01 |
| Gesamt | compound | 10 | 0 | -14.22 | -16.88 | 2.66 | +0.02 |
| Gesamt | fixed | 10 | 0 | -14.31 | -16.99 | 2.68 | +0.02 |

### Historische 30 Tage · 21.11.2026 20:00 UTC bis 21.12.2026 20:00 UTC

| Markt | Modell | Zu | Offen | Netto | Stress | Kosten | Funding |
|---|---|---:|---:|---:|---:|---:|---:|
| BTC | compound | 13 | 1 | +16.72 | +13.58 | 3.14 | +0.07 |
| BTC | fixed | 13 | 1 | +16.64 | +13.56 | 3.08 | +0.07 |
| ICP | compound | 11 | 1 | +25.92 | +23.88 | 2.04 | +0.10 |
| ICP | fixed | 11 | 1 | +25.41 | +23.44 | 1.97 | +0.10 |
| ETC | compound | 9 | 0 | +21.76 | +20.23 | 1.53 | +0.03 |
| ETC | fixed | 9 | 0 | +21.37 | +19.87 | 1.49 | +0.03 |
| Gesamt | compound | 33 | 2 | +64.39 | +57.69 | 6.70 | +0.20 |
| Gesamt | fixed | 33 | 2 | +63.42 | +56.87 | 6.55 | +0.19 |


## V12.152 · Meridian Top 50

OKX · 30 Tage bis 21.12.2026 20:00 UTC exklusiv. 40/50 Märkte aus der festen Meridian-Liste. Die Auswahl ist rückblickend und kann Überlebensverzerrungen enthalten.

| Schwelle | Modell | Ø Netto | Median | Ø Stress | Ø ohne 3 | Positiv |
|---|---|---:|---:|---:|---:|---:|
| 0.5 % | fixed | +10,25 | -28,70 | -57,00 | -157,90 | 15/40 |
| 0.5 % | trail | -29,67 | -66,73 | -100,25 | -189,83 | 12/40 |
| 1.0 % | fixed | +39,60 | +10,42 | -11,83 | -118,98 | 24/40 |
| 1.0 % | trail | -3,19 | -8,18 | -57,14 | -151,10 | 18/40 |
| 1.5 % | fixed | +59,71 | +36,79 | +22,01 | -91,45 | 28/40 |
| 1.5 % | trail | +18,02 | +15,88 | -21,86 | -121,76 | 22/40 |
| 2.0 % | fixed | +44,02 | +32,40 | +17,29 | -84,60 | 26/40 |
| 2.0 % | trail | +13,00 | +14,55 | -15,14 | -102,96 | 22/40 |

Ausgeschlossen · BGB, BTW, HTX, JST, LEO, M, QNT, RAIN, WBT, XMR

| Markt · fix | 0,5 % | 1 % | 1,5 % | 2 % |
|---|---:|---:|---:|---:|
| ETH | +15,10 | +30,47 | +69,14 | +140,83 |
| BNB | +39,70 | +78,44 | +54,50 | +22,07 |
| XRP | -132,69 | -87,91 | -64,11 | -101,59 |
| SOL | -66,33 | +123,50 | +106,34 | +76,61 |
| TRX | -16,34 | -4,78 | +0,00 | +0,00 |
| HYPE | -74,39 | +49,34 | -39,88 | -23,02 |
| ZEC | -183,83 | -47,15 | +68,81 | +103,65 |
| DOGE | -68,42 | +0,48 | +54,99 | +18,42 |
| LINK | -19,21 | -8,92 | +12,25 | +49,43 |
| ADA | -21,16 | -81,54 | -112,11 | +71,71 |
| XLM | -101,49 | -42,54 | -39,48 | -85,23 |
| BCH | -36,24 | +50,18 | +115,80 | +11,29 |
| LTC | +108,08 | +79,46 | +154,50 | +113,94 |
| CC | -97,09 | +8,58 | +4,30 | -122,81 |
| NEAR | -170,47 | -220,41 | -174,37 | +26,97 |
| UNI | -140,48 | +6,31 | +97,60 | +56,96 |
| AVAX | +40,46 | +36,27 | +2,02 | +36,43 |
| SUI | -7,56 | +25,41 | +115,87 | +59,96 |
| GRAM | -148,71 | +5,76 | +64,73 | +28,36 |
| HBAR | -68,40 | -143,55 | -39,36 | -73,22 |
| TAO | -143,48 | -123,02 | +63,19 | +61,19 |
| SHIB | -59,34 | -26,86 | +50,27 | -1,56 |
| CRO | -19,41 | +12,26 | -19,53 | -86,76 |
| ENA | +120,48 | +233,83 | +213,08 | +181,48 |
| PEPE | +67,58 | -4,23 | +31,89 | +122,99 |
| OKB | +25,99 | +44,71 | +11,96 | +53,52 |
| VVV | +683,47 | +504,59 | +184,03 | +126,37 |
| AAVE | -60,41 | -65,89 | -92,07 | -100,79 |
| MORPHO | +108,72 | +199,73 | -80,61 | -225,78 |
| SKY | -262,83 | -162,01 | -182,98 | -152,49 |
| PIEVERSE | +453,56 | +533,73 | +625,42 | +497,52 |
| DOT | -136,56 | -128,66 | +41,70 | -45,94 |
| ASTER | -209,70 | +24,98 | +18,88 | -84,50 |
| ALGO | +715,50 | +446,23 | +585,07 | +546,66 |
| PUMP | +249,82 | +249,82 | +178,51 | +79,57 |
| WLD | +273,24 | -51,44 | +3,48 | +46,54 |
| ONDO | -171,09 | -193,06 | -85,30 | -45,80 |
| ICP | +21,31 | +62,01 | +21,04 | +8,43 |
| ETC | -107,35 | +152,12 | +162,47 | +109,13 |
| ARB | +9,92 | +17,76 | +206,47 | +260,43 |

Reversal inklusive 7 Basispunkten pauschal je Seite für Gebühren und Slippage sowie realisierter Fundingraten auf den Eröffnungskurs. Offene Positionen enthalten eine Ausstiegsreserve. Stress verdoppelt Handelskosten bei unverändertem Funding. Kerzenkurse garantieren keine Ausführung.

[Langzeitdaten](year.json) · [Marktvergleich](screen.json) · [Short-Trio](trio.json)
