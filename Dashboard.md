# Meridian V12.171–175 · Paarvergleich und Marktdaten

Historische OKX-Simulation · 2026-12-01 bis 2026-12-25 exklusiv, Vergleich ab 2026-11-07. UTC, je 1.000 USDT, getrennte Konten.

## V12.172, 174 und 175 · ETH/BTC und SOL/BTC

| Regel | Vorher | Paare | Blockiert | Brutto | Kosten | Funding | Netto | Stress | Ohne 3 | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Relative Stärke | -12.91 | 41 | 0 | -1.88 | 16.42 | +0.05 | -18.25 | -34.67 | -29.14 | 2.19 |
| Relative Stärke + Hürde | -12.91 | 41 | 0 | -1.88 | 16.42 | +0.05 | -18.25 | -34.67 | -29.14 | 2.19 |
| Claude | -4.04 | 35 | 0 | -4.57 | 14.00 | -0.02 | -18.59 | -32.59 | -23.66 | 2.03 |
| Claude + Hürde | -4.95 | 32 | 3 | -6.04 | 12.80 | -0.02 | -18.87 | -31.67 | -23.94 | 2.01 |
| Codex | -9.15 | 30 | 0 | -3.67 | 11.99 | -0.02 | -15.68 | -27.67 | -22.09 | 1.75 |
| Codex + Hürde | -9.64 | 25 | 7 | -10.45 | 9.99 | -0.01 | -20.46 | -30.45 | -24.53 | 2.15 |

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
| Alle | 336 | 190 | 25.33 | -23.33 | -48.66 | -43.71 |
| Kontrolle Umsatz | 336 | 190 | 25.33 | -23.33 | -48.66 | -43.71 |
| Taker-Richtung | 210 | 142 | 18.93 | +2.54 | -16.40 | -15.27 |
| Kontrolle Buch und OI | 336 | 190 | 25.33 | -23.33 | -48.66 | -43.71 |
| Taker + Buch | 71 | 61 | 8.13 | -5.55 | -13.68 | -19.92 |
| Taker + Buch + OI | 28 | 26 | 3.45 | -1.36 | -4.81 | -15.18 |

## V12.171 · Öffentliche OKX-Stichprobe

Start 2026-12-26 03:53:48 UTC · Liquidationen ok · BTC/ETH/SOL 0 · andere 3. Nur veröffentlichte Ereignisse im Messfenster, kein vollständiger Tageswert. Keine Rückübertragung in die Historie.
Bybit separat · empty · BTC/ETH/SOL 0. Fehler bedeuten fehlende Daten, leere Stichproben bedeuten keine empfangenen Ereignisse.

| Markt | OI USD | Buchanteil Bid % | Taker-Käufe % | Historische Buch- / Umsatz- / OI-Punkte |
|---|---:|---:|---:|---|
| BTC | 1706463535 | 62.1 | 85.6 | 2304 / 2304 / 2304 von je 2304 |
| ETH | 1061871197 | 80.1 | 42.1 | 2304 / 2304 / 2304 von je 2304 |
| SOL | 172334655 | 45.5 | 66.7 | 2304 / 2304 / 2304 von je 2304 |

[Prüfdaten](report.json) · [Einzeltrades](trades.json) · [Lauf](https://github.com/Achi1984/meridian/actions/runs/51893107445)
