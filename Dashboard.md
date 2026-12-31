# Meridian V12.171–175 · Paarvergleich und Marktdaten

Historische OKX-Simulation · 2026-12-06 bis 2026-12-30 exklusiv, Vergleich ab 2026-11-12. UTC, je 1.000 USDT, getrennte Konten.

## V12.172, 174 und 175 · ETH/BTC und SOL/BTC

| Regel | Vorher | Paare | Blockiert | Brutto | Kosten | Funding | Netto | Stress | Ohne 3 | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Relative Stärke | -17.92 | 31 | 0 | +1.14 | 12.43 | +0.02 | -11.27 | -23.70 | -18.41 | 1.59 |
| Relative Stärke + Hürde | -17.92 | 31 | 0 | +1.14 | 12.43 | +0.02 | -11.27 | -23.70 | -18.41 | 1.59 |
| Claude | -24.15 | 26 | 0 | +9.56 | 10.41 | +0.01 | -0.84 | -11.24 | -5.91 | 0.60 |
| Claude + Hürde | -24.75 | 23 | 6 | +8.74 | 9.21 | -0.00 | -0.47 | -9.68 | -5.55 | 0.58 |
| Codex | -25.58 | 18 | 0 | +6.74 | 7.22 | +0.00 | -0.47 | -7.69 | -6.09 | 0.76 |
| Codex + Hürde | -27.88 | 16 | 3 | +2.98 | 6.41 | +0.01 | -3.42 | -9.83 | -6.71 | 0.67 |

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
| Alle | 336 | 197 | 26.30 | -52.05 | -78.35 | -60.86 |
| Kontrolle Umsatz | 336 | 197 | 26.30 | -52.05 | -78.35 | -60.86 |
| Taker-Richtung | 226 | 153 | 20.42 | -31.35 | -51.77 | -40.16 |
| Kontrolle Buch und OI | 336 | 197 | 26.30 | -52.05 | -78.35 | -60.86 |
| Taker + Buch | 76 | 67 | 8.94 | -18.47 | -27.41 | -25.23 |
| Taker + Buch + OI | 25 | 24 | 3.20 | -11.92 | -15.12 | -14.65 |

## V12.171 · Öffentliche OKX-Stichprobe

Start 2026-12-31 03:53:35 UTC · Liquidationen ok · BTC/ETH/SOL 0 · andere 10. Nur veröffentlichte Ereignisse im Messfenster, kein vollständiger Tageswert. Keine Rückübertragung in die Historie.
Bybit separat · empty · BTC/ETH/SOL 0. Fehler bedeuten fehlende Daten, leere Stichproben bedeuten keine empfangenen Ereignisse.

| Markt | OI USD | Buchanteil Bid % | Taker-Käufe % | Historische Buch- / Umsatz- / OI-Punkte |
|---|---:|---:|---:|---|
| BTC | 1741171118 | 88.9 | 93.1 | 2304 / 2304 / 2304 von je 2304 |
| ETH | 1150313213 | 91.7 | 95.7 | 2304 / 2304 / 2304 von je 2304 |
| SOL | 182997235 | 59.7 | 99.6 | 2304 / 2304 / 2304 von je 2304 |

[Prüfdaten](report.json) · [Einzeltrades](trades.json) · [Lauf](https://github.com/Achi1984/meridian/actions/runs/52897122365)
