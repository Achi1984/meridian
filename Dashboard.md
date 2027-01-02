# Meridian V12.171–175 · Paarvergleich und Marktdaten

Historische OKX-Simulation · 2026-12-08 bis 2027-01-01 exklusiv, Vergleich ab 2026-11-14. UTC, je 1.000 USDT, getrennte Konten.

## V12.172, 174 und 175 · ETH/BTC und SOL/BTC

| Regel | Vorher | Paare | Blockiert | Brutto | Kosten | Funding | Netto | Stress | Ohne 3 | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Relative Stärke | -9.46 | 25 | 0 | -5.88 | 10.01 | +0.02 | -15.87 | -25.88 | -18.66 | 1.62 |
| Relative Stärke + Hürde | -9.46 | 25 | 0 | -5.88 | 10.01 | +0.02 | -15.87 | -25.88 | -18.66 | 1.62 |
| Claude | -23.41 | 27 | 0 | +11.64 | 10.80 | -0.00 | +0.84 | -9.96 | -4.38 | 0.78 |
| Claude + Hürde | -24.01 | 23 | 10 | +11.11 | 9.20 | -0.00 | +1.91 | -7.29 | -3.31 | 0.63 |
| Codex | -18.53 | 14 | 0 | +2.48 | 5.61 | -0.01 | -3.13 | -8.74 | -6.87 | 0.75 |
| Codex + Hürde | -26.71 | 12 | 2 | +4.54 | 4.80 | -0.00 | -0.27 | -5.07 | -4.00 | 0.46 |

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
| Alle | 358 | 198 | 26.43 | -37.69 | -64.12 | -46.55 |
| Kontrolle Umsatz | 358 | 198 | 26.43 | -37.69 | -64.12 | -46.55 |
| Taker-Richtung | 238 | 157 | 20.96 | -26.69 | -47.65 | -35.50 |
| Kontrolle Buch und OI | 358 | 198 | 26.43 | -37.69 | -64.12 | -46.55 |
| Taker + Buch | 78 | 67 | 8.95 | -10.15 | -19.09 | -17.30 |
| Taker + Buch + OI | 23 | 22 | 2.93 | -10.95 | -13.88 | -13.36 |

## V12.171 · Öffentliche OKX-Stichprobe

Start 2027-01-02 03:54:03 UTC · Liquidationen ok · BTC/ETH/SOL 0 · andere 2. Nur veröffentlichte Ereignisse im Messfenster, kein vollständiger Tageswert. Keine Rückübertragung in die Historie.
Bybit separat · empty · BTC/ETH/SOL 0. Fehler bedeuten fehlende Daten, leere Stichproben bedeuten keine empfangenen Ereignisse.

| Markt | OI USD | Buchanteil Bid % | Taker-Käufe % | Historische Buch- / Umsatz- / OI-Punkte |
|---|---:|---:|---:|---|
| BTC | 1600274860 | 71.0 | 92.7 | 2304 / 2304 / 2304 von je 2304 |
| ETH | 1029021537 | 53.8 | 64.4 | 2304 / 2304 / 2304 von je 2304 |
| SOL | 178804833 | 46.0 | 97.5 | 2304 / 2304 / 2304 von je 2304 |

[Prüfdaten](report.json) · [Einzeltrades](trades.json) · [Lauf](https://github.com/Achi1984/meridian/actions/runs/53244722311)
