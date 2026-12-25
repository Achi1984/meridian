# Meridian V12.171–175 · Paarvergleich und Marktdaten

Historische OKX-Simulation · 2026-11-30 bis 2026-12-24 exklusiv, Vergleich ab 2026-11-06. UTC, je 1.000 USDT, getrennte Konten.

## V12.172, 174 und 175 · ETH/BTC und SOL/BTC

| Regel | Vorher | Paare | Blockiert | Brutto | Kosten | Funding | Netto | Stress | Ohne 3 | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Relative Stärke | -14.44 | 41 | 0 | -1.88 | 16.42 | +0.05 | -18.25 | -34.67 | -29.14 | 2.19 |
| Relative Stärke + Hürde | -14.44 | 41 | 0 | -1.88 | 16.42 | +0.05 | -18.25 | -34.67 | -29.14 | 2.19 |
| Claude | -4.04 | 34 | 0 | -4.94 | 13.60 | -0.02 | -18.55 | -32.16 | -23.63 | 2.03 |
| Claude + Hürde | -4.95 | 31 | 3 | -6.40 | 12.41 | -0.02 | -18.83 | -31.24 | -23.91 | 2.01 |
| Codex | -8.53 | 29 | 0 | -3.80 | 11.59 | -0.02 | -15.41 | -27.00 | -21.82 | 1.75 |
| Codex + Hürde | -9.02 | 24 | 7 | -10.58 | 9.60 | -0.01 | -20.19 | -29.78 | -24.26 | 2.09 |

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
| Alle | 333 | 189 | 25.20 | -20.53 | -45.73 | -40.91 |
| Kontrolle Umsatz | 333 | 189 | 25.20 | -20.53 | -45.73 | -40.91 |
| Taker-Richtung | 206 | 142 | 18.93 | +0.95 | -17.99 | -16.86 |
| Kontrolle Buch und OI | 333 | 189 | 25.20 | -20.53 | -45.73 | -40.91 |
| Taker + Buch | 71 | 61 | 8.13 | -4.30 | -12.44 | -18.68 |
| Taker + Buch + OI | 28 | 26 | 3.45 | -0.01 | -3.46 | -13.82 |

## V12.171 · Öffentliche OKX-Stichprobe

Start 2026-12-25 03:53:46 UTC · Liquidationen empty · BTC/ETH/SOL 0 · andere 0. Nur veröffentlichte Ereignisse im Messfenster, kein vollständiger Tageswert. Keine Rückübertragung in die Historie.
Bybit separat · empty · BTC/ETH/SOL 0. Fehler bedeuten fehlende Daten, leere Stichproben bedeuten keine empfangenen Ereignisse.

| Markt | OI USD | Buchanteil Bid % | Taker-Käufe % | Historische Buch- / Umsatz- / OI-Punkte |
|---|---:|---:|---:|---|
| BTC | 1661045234 | 44.8 | 58.8 | 2304 / 2304 / 2304 von je 2304 |
| ETH | 1033126878 | 66.3 | 49.0 | 2304 / 2304 / 2304 von je 2304 |
| SOL | 172365833 | 46.8 | 45.4 | 2304 / 2304 / 2304 von je 2304 |

[Prüfdaten](report.json) · [Einzeltrades](trades.json) · [Lauf](https://github.com/Achi1984/meridian/actions/runs/51720263361)
