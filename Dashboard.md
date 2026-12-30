# Meridian V12.171–175 · Paarvergleich und Marktdaten

Historische OKX-Simulation · 2026-12-05 bis 2026-12-29 exklusiv, Vergleich ab 2026-11-11. UTC, je 1.000 USDT, getrennte Konten.

## V12.172, 174 und 175 · ETH/BTC und SOL/BTC

| Regel | Vorher | Paare | Blockiert | Brutto | Kosten | Funding | Netto | Stress | Ohne 3 | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Relative Stärke | -6.19 | 35 | 0 | +0.26 | 14.04 | +0.03 | -13.75 | -27.79 | -22.88 | 1.55 |
| Relative Stärke + Hürde | -6.19 | 35 | 0 | +0.26 | 14.04 | +0.03 | -13.75 | -27.79 | -22.88 | 1.55 |
| Claude | -24.71 | 26 | 0 | +9.56 | 10.41 | +0.01 | -0.84 | -11.24 | -5.91 | 0.60 |
| Claude + Hürde | -25.40 | 23 | 6 | +8.74 | 9.21 | -0.00 | -0.47 | -9.68 | -5.55 | 0.58 |
| Codex | -26.10 | 21 | 0 | +8.02 | 8.43 | +0.00 | -0.41 | -8.84 | -6.80 | 0.75 |
| Codex + Hürde | -27.79 | 18 | 5 | +4.67 | 7.22 | +0.01 | -2.55 | -9.77 | -6.62 | 0.67 |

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
| Alle | 332 | 194 | 25.90 | -51.32 | -77.22 | -61.38 |
| Kontrolle Umsatz | 332 | 194 | 25.90 | -51.32 | -77.22 | -61.38 |
| Taker-Richtung | 224 | 152 | 20.29 | -29.75 | -50.04 | -39.81 |
| Kontrolle Buch und OI | 332 | 194 | 25.90 | -51.32 | -77.22 | -61.38 |
| Taker + Buch | 77 | 68 | 9.07 | -14.68 | -23.75 | -23.83 |
| Taker + Buch + OI | 26 | 25 | 3.33 | -8.13 | -11.46 | -13.80 |

## V12.171 · Öffentliche OKX-Stichprobe

Start 2026-12-30 03:53:41 UTC · Liquidationen ok · BTC/ETH/SOL 20 · andere 11. Nur veröffentlichte Ereignisse im Messfenster, kein vollständiger Tageswert. Keine Rückübertragung in die Historie.
Bybit separat · ok · BTC/ETH/SOL 16. Fehler bedeuten fehlende Daten, leere Stichproben bedeuten keine empfangenen Ereignisse.

| Markt | OI USD | Buchanteil Bid % | Taker-Käufe % | Historische Buch- / Umsatz- / OI-Punkte |
|---|---:|---:|---:|---|
| BTC | 1604627483 | 56.4 | 13.5 | 2304 / 2304 / 2304 von je 2304 |
| ETH | 1052075598 | 65.5 | 30.9 | 2304 / 2304 / 2304 von je 2304 |
| SOL | 168036518 | 62.6 | 64.6 | 2304 / 2304 / 2304 von je 2304 |

[Prüfdaten](report.json) · [Einzeltrades](trades.json) · [Lauf](https://github.com/Achi1984/meridian/actions/runs/52674555497)
