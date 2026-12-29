# Meridian V12.171–175 · Paarvergleich und Marktdaten

Historische OKX-Simulation · 2026-12-04 bis 2026-12-28 exklusiv, Vergleich ab 2026-11-10. UTC, je 1.000 USDT, getrennte Konten.

## V12.172, 174 und 175 · ETH/BTC und SOL/BTC

| Regel | Vorher | Paare | Blockiert | Brutto | Kosten | Funding | Netto | Stress | Ohne 3 | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Relative Stärke | -9.29 | 39 | 0 | -5.02 | 15.62 | +0.03 | -20.61 | -36.24 | -31.51 | 2.20 |
| Relative Stärke + Hürde | -9.29 | 39 | 0 | -5.02 | 15.62 | +0.03 | -20.61 | -36.24 | -31.51 | 2.20 |
| Claude | -23.62 | 26 | 0 | +11.04 | 10.39 | +0.01 | +0.66 | -9.73 | -4.41 | 0.57 |
| Claude + Hürde | -24.32 | 24 | 2 | +9.77 | 9.59 | +0.01 | +0.18 | -9.41 | -4.89 | 0.57 |
| Codex | -25.99 | 25 | 0 | +10.53 | 10.00 | +0.01 | +0.54 | -9.46 | -5.88 | 0.82 |
| Codex + Hürde | -26.48 | 20 | 7 | +3.75 | 8.00 | +0.01 | -4.24 | -12.24 | -8.31 | 0.73 |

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
| Alle | 337 | 193 | 25.75 | -33.83 | -59.58 | -54.22 |
| Kontrolle Umsatz | 337 | 193 | 25.75 | -33.83 | -59.58 | -54.22 |
| Taker-Richtung | 225 | 151 | 20.14 | -10.20 | -30.34 | -28.00 |
| Kontrolle Buch und OI | 337 | 193 | 25.75 | -33.83 | -59.58 | -54.22 |
| Taker + Buch | 76 | 66 | 8.80 | -7.71 | -16.51 | -22.08 |
| Taker + Buch + OI | 26 | 25 | 3.32 | -1.31 | -4.64 | -13.23 |

## V12.171 · Öffentliche OKX-Stichprobe

Start 2026-12-29 04:01:54 UTC · Liquidationen ok · BTC/ETH/SOL 0 · andere 1. Nur veröffentlichte Ereignisse im Messfenster, kein vollständiger Tageswert. Keine Rückübertragung in die Historie.
Bybit separat · empty · BTC/ETH/SOL 0. Fehler bedeuten fehlende Daten, leere Stichproben bedeuten keine empfangenen Ereignisse.

| Markt | OI USD | Buchanteil Bid % | Taker-Käufe % | Historische Buch- / Umsatz- / OI-Punkte |
|---|---:|---:|---:|---|
| BTC | 1640585359 | 37.3 | 27.7 | 2304 / 2304 / 2304 von je 2304 |
| ETH | 1074220713 | 75.0 | 98.3 | 2304 / 2304 / 2304 von je 2304 |
| SOL | 169292660 | 57.1 | 31.6 | 2304 / 2304 / 2304 von je 2304 |

[Prüfdaten](report.json) · [Einzeltrades](trades.json) · [Lauf](https://github.com/Achi1984/meridian/actions/runs/52445501191)
