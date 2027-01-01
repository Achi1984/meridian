# Meridian V12.171–175 · Paarvergleich und Marktdaten

Historische OKX-Simulation · 2026-12-07 bis 2026-12-31 exklusiv, Vergleich ab 2026-11-13. UTC, je 1.000 USDT, getrennte Konten.

## V12.172, 174 und 175 · ETH/BTC und SOL/BTC

| Regel | Vorher | Paare | Blockiert | Brutto | Kosten | Funding | Netto | Stress | Ohne 3 | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Relative Stärke | -15.16 | 26 | 0 | -0.70 | 10.40 | +0.02 | -11.08 | -21.49 | -17.00 | 1.55 |
| Relative Stärke + Hürde | -15.16 | 26 | 0 | -0.70 | 10.40 | +0.02 | -11.08 | -21.49 | -17.00 | 1.55 |
| Claude | -22.90 | 26 | 0 | +6.81 | 10.40 | -0.00 | -3.60 | -14.00 | -8.67 | 0.78 |
| Claude + Hürde | -23.50 | 22 | 10 | +6.28 | 8.80 | -0.00 | -2.53 | -11.34 | -7.60 | 0.63 |
| Codex | -23.50 | 15 | 0 | +3.47 | 6.02 | -0.00 | -2.55 | -8.57 | -8.17 | 0.76 |
| Codex + Hürde | -25.80 | 13 | 3 | -0.29 | 5.21 | -0.00 | -5.50 | -10.71 | -8.50 | 0.62 |

Je 500 USDT pro Paar. Bei Einstieg maximal 125 USDT je Seite, gleicher Nominalwert, keine Beta-Absicherung. Nächste Viertelstunden-Eröffnung, beide Seiten nach 4 h zur Eröffnung schließen. Kein Einstieg ohne vollständigen Ausstieg im Fenster. Je Ausführung 5 bp Gebühr und 3 bp Slippage. Funding mit historischen Sätzen zum Eröffnungskurs. Stress verdoppelt Handelskosten. Ohne 3 entfernt bis zu drei größte Nettogewinner bei identischen Mengen.

- Relative Stärke wie V12.170 mit gegenläufigem BTC-Bein.
- Claude · Umkehr des logarithmischen Kursverhältnisses nach 4 h Bewegung von mindestens 40 bp und zwei Vierstunden-Standardabweichungen (4 × Stichprobenstreuung der 95 Viertelstundenänderungen). Letzte Änderung gegen den Schub.
- Codex · R = Altcoin-Schlusskurs / BTC-Schlusskurs. Gegen einen 4-h-Schub von mindestens 1,5 % im Verhältnis R handeln, sobald die unmittelbar folgende Viertelstunde mindestens 0,2 % zurückläuft und das mittlere Altcoin-Volumen der letzten vier Schubkerzen mindestens 1,4-mal den Median der vorigen 91 Kerzen erreicht.
- Hürde · Ein Viertel der absoluten 4-h-Logbewegung muss vier Ausführungen zu je 8 bp und die nachteiligen Fundingraten der vorigen vier Stunden übersteigen. Szenario, keine Gewinnprognose.

## V12.173 · Volumenausbruch

Binance USD-M als externes Signal. Letztes gemeinsames −1/+1-%-Band vor Einstieg (Bid/Ask nach Vorzeichen, höchstens 90 s alt, beide Seiten aktiv), Anteil der Taker-Käufe in der abgeschlossenen Viertelstunde, OI-Änderung von −20 bis −5 Minuten. Lücken bleiben offen.
OKX wie V12.170 mit 1,5 % Stopp und vier Stunden Höchstdauer. Kauf- bzw. Verkaufsanteil mindestens 55 %, Buchmehrheit in Signalrichtung, optional steigendes OI. Die Kontrollen nutzen nur Signale mit den jeweils erforderlichen Daten.

| Variante | Signale | Trades | Kosten | Netto | Stress | Ohne 3 |
|---|---:|---:|---:|---:|---:|---:|
| Alle | 343 | 198 | 26.43 | -46.51 | -72.94 | -55.31 |
| Kontrolle Umsatz | 343 | 198 | 26.43 | -46.51 | -72.94 | -55.31 |
| Taker-Richtung | 229 | 157 | 20.96 | -33.83 | -54.79 | -42.64 |
| Kontrolle Buch und OI | 343 | 198 | 26.43 | -46.51 | -72.94 | -55.31 |
| Taker + Buch | 77 | 68 | 9.08 | -14.34 | -23.41 | -21.10 |
| Taker + Buch + OI | 24 | 23 | 3.07 | -9.54 | -12.61 | -12.27 |

## V12.171 · Öffentliche OKX-Stichprobe

Start 2027-01-01 03:53:44 UTC · Liquidationen empty · BTC/ETH/SOL 0 · andere 0. Nur veröffentlichte Ereignisse im Messfenster, kein vollständiger Tageswert. Keine Rückübertragung in die Historie.
Bybit separat · empty · BTC/ETH/SOL 0. Fehler bedeuten fehlende Daten, leere Stichproben bedeuten keine empfangenen Ereignisse.

| Markt | OI USD | Buchanteil Bid % | Taker-Käufe % | Historische Buch- / Umsatz- / OI-Punkte |
|---|---:|---:|---:|---|
| BTC | 1675856118 | 79.6 | 85.0 | 2304 / 2304 / 2304 von je 2304 |
| ETH | 1039177431 | 63.0 | 96.3 | 2304 / 2304 / 2304 von je 2304 |
| SOL | 177209352 | 54.5 | 94.2 | 2304 / 2304 / 2304 von je 2304 |

[Prüfdaten](report.json) · [Einzeltrades](trades.json) · [Lauf](https://github.com/Achi1984/meridian/actions/runs/53084915406)
