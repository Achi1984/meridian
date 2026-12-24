# Meridian V12.171–175 · Paarvergleich und Marktdaten

Historische OKX-Simulation · 2026-11-29 bis 2026-12-23 exklusiv, Vergleich ab 2026-11-05. UTC, je 1.000 USDT, getrennte Konten.

## V12.172, 174 und 175 · ETH/BTC und SOL/BTC

| Regel | Vorher | Paare | Blockiert | Brutto | Kosten | Funding | Netto | Stress | Ohne 3 | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Relative Stärke | -15.30 | 40 | 0 | -2.45 | 16.03 | +0.05 | -18.42 | -34.44 | -29.31 | 2.19 |
| Relative Stärke + Hürde | -15.30 | 40 | 0 | -2.45 | 16.03 | +0.05 | -18.42 | -34.44 | -29.31 | 2.19 |
| Claude | -4.91 | 33 | 0 | -3.67 | 13.21 | -0.02 | -16.90 | -30.12 | -21.98 | 2.03 |
| Claude + Hürde | -5.12 | 29 | 6 | -5.85 | 11.62 | -0.02 | -17.49 | -29.10 | -22.56 | 2.01 |
| Codex | -11.47 | 29 | 0 | -3.80 | 11.59 | -0.02 | -15.41 | -27.00 | -21.82 | 1.75 |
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
| Alle | 345 | 199 | 26.53 | -28.51 | -55.04 | -48.89 |
| Kontrolle Umsatz | 345 | 199 | 26.53 | -28.51 | -55.04 | -48.89 |
| Taker-Richtung | 217 | 152 | 20.26 | -6.87 | -27.13 | -24.68 |
| Kontrolle Buch und OI | 345 | 199 | 26.53 | -28.51 | -55.04 | -48.89 |
| Taker + Buch | 75 | 65 | 8.67 | -2.77 | -11.44 | -17.15 |
| Taker + Buch + OI | 27 | 25 | 3.32 | +3.68 | +0.36 | -10.14 |

## V12.171 · Öffentliche OKX-Stichprobe

Start 2026-12-24 03:54:18 UTC · Liquidationen ok · BTC/ETH/SOL 0 · andere 1. Nur veröffentlichte Ereignisse im Messfenster, kein vollständiger Tageswert. Keine Rückübertragung in die Historie.
Bybit separat · empty · BTC/ETH/SOL 0. Fehler bedeuten fehlende Daten, leere Stichproben bedeuten keine empfangenen Ereignisse.

| Markt | OI USD | Buchanteil Bid % | Taker-Käufe % | Historische Buch- / Umsatz- / OI-Punkte |
|---|---:|---:|---:|---|
| BTC | 1543964925 | 96.5 | 99.8 | 2304 / 2304 / 2304 von je 2304 |
| ETH | 1008287357 | 76.9 | 88.4 | 2304 / 2304 / 2304 von je 2304 |
| SOL | 161165094 | 49.5 | 81.4 | 2304 / 2304 / 2304 von je 2304 |

[Prüfdaten](report.json) · [Einzeltrades](trades.json) · [Lauf](https://github.com/Achi1984/meridian/actions/runs/51504358947)
