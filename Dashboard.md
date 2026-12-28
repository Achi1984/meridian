# Meridian V12.171–175 · Paarvergleich und Marktdaten

Historische OKX-Simulation · 2026-12-03 bis 2026-12-27 exklusiv, Vergleich ab 2026-11-09. UTC, je 1.000 USDT, getrennte Konten.

## V12.172, 174 und 175 · ETH/BTC und SOL/BTC

| Regel | Vorher | Paare | Blockiert | Brutto | Kosten | Funding | Netto | Stress | Ohne 3 | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Relative Stärke | -12.73 | 40 | 0 | -1.66 | 16.02 | +0.05 | -17.63 | -33.65 | -28.53 | 2.19 |
| Relative Stärke + Hürde | -12.73 | 40 | 0 | -1.66 | 16.02 | +0.05 | -17.63 | -33.65 | -28.53 | 2.19 |
| Claude | -5.57 | 33 | 0 | -4.30 | 13.20 | -0.01 | -17.51 | -30.71 | -22.59 | 1.92 |
| Claude + Hürde | -6.26 | 31 | 2 | -5.58 | 12.40 | -0.02 | -18.00 | -30.40 | -23.07 | 1.92 |
| Codex | -9.60 | 30 | 0 | -3.67 | 11.99 | -0.02 | -15.68 | -27.67 | -22.09 | 1.75 |
| Codex + Hürde | -10.09 | 25 | 7 | -10.45 | 9.99 | -0.01 | -20.46 | -30.45 | -24.53 | 2.15 |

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
| Alle | 346 | 191 | 25.46 | -17.69 | -43.15 | -38.07 |
| Kontrolle Umsatz | 346 | 191 | 25.46 | -17.69 | -43.15 | -38.07 |
| Taker-Richtung | 219 | 146 | 19.46 | +5.59 | -13.88 | -12.22 |
| Kontrolle Buch und OI | 346 | 191 | 25.46 | -17.69 | -43.15 | -38.07 |
| Taker + Buch | 74 | 63 | 8.40 | -3.10 | -11.50 | -17.48 |
| Taker + Buch + OI | 27 | 25 | 3.32 | +1.20 | -2.12 | -12.61 |

## V12.171 · Öffentliche OKX-Stichprobe

Start 2026-12-28 03:53:55 UTC · Liquidationen ok · BTC/ETH/SOL 0 · andere 8. Nur veröffentlichte Ereignisse im Messfenster, kein vollständiger Tageswert. Keine Rückübertragung in die Historie.
Bybit separat · empty · BTC/ETH/SOL 0. Fehler bedeuten fehlende Daten, leere Stichproben bedeuten keine empfangenen Ereignisse.

| Markt | OI USD | Buchanteil Bid % | Taker-Käufe % | Historische Buch- / Umsatz- / OI-Punkte |
|---|---:|---:|---:|---|
| BTC | 1677099778 | 23.4 | 45.7 | 2304 / 2304 / 2304 von je 2304 |
| ETH | 1083009201 | 61.6 | 65.8 | 2304 / 2304 / 2304 von je 2304 |
| SOL | 166812177 | 45.6 | 78.3 | 2304 / 2304 / 2304 von je 2304 |

[Prüfdaten](report.json) · [Einzeltrades](trades.json) · [Lauf](https://github.com/Achi1984/meridian/actions/runs/52220146877)
