# Meridian V12.171–175 · Paarvergleich und Marktdaten

Historische OKX-Simulation · 2026-12-02 bis 2026-12-26 exklusiv, Vergleich ab 2026-11-08. UTC, je 1.000 USDT, getrennte Konten.

## V12.172, 174 und 175 · ETH/BTC und SOL/BTC

| Regel | Vorher | Paare | Blockiert | Brutto | Kosten | Funding | Netto | Stress | Ohne 3 | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Relative Stärke | -12.91 | 41 | 0 | -1.88 | 16.42 | +0.05 | -18.25 | -34.67 | -29.14 | 2.19 |
| Relative Stärke + Hürde | -12.91 | 41 | 0 | -1.88 | 16.42 | +0.05 | -18.25 | -34.67 | -29.14 | 2.19 |
| Claude | -5.12 | 33 | 0 | -4.30 | 13.20 | -0.01 | -17.51 | -30.71 | -22.59 | 1.92 |
| Claude + Hürde | -5.81 | 31 | 2 | -5.58 | 12.40 | -0.02 | -18.00 | -30.40 | -23.07 | 1.92 |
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
| Alle | 342 | 191 | 25.46 | -22.16 | -47.62 | -42.55 |
| Kontrolle Umsatz | 342 | 191 | 25.46 | -22.16 | -47.62 | -42.55 |
| Taker-Richtung | 214 | 144 | 19.20 | +2.03 | -17.17 | -15.78 |
| Kontrolle Buch und OI | 342 | 191 | 25.46 | -22.16 | -47.62 | -42.55 |
| Taker + Buch | 72 | 61 | 8.13 | -3.55 | -11.68 | -17.93 |
| Taker + Buch + OI | 28 | 26 | 3.45 | -0.58 | -4.04 | -14.40 |

## V12.171 · Öffentliche OKX-Stichprobe

Start 2026-12-27 03:53:45 UTC · Liquidationen ok · BTC/ETH/SOL 0 · andere 1. Nur veröffentlichte Ereignisse im Messfenster, kein vollständiger Tageswert. Keine Rückübertragung in die Historie.
Bybit separat · empty · BTC/ETH/SOL 0. Fehler bedeuten fehlende Daten, leere Stichproben bedeuten keine empfangenen Ereignisse.

| Markt | OI USD | Buchanteil Bid % | Taker-Käufe % | Historische Buch- / Umsatz- / OI-Punkte |
|---|---:|---:|---:|---|
| BTC | 1705810947 | 18.0 | 2.6 | 2304 / 2304 / 2304 von je 2304 |
| ETH | 1097783018 | 27.6 | 10.6 | 2304 / 2304 / 2304 von je 2304 |
| SOL | 171634361 | 48.9 | 8.4 | 2304 / 2304 / 2304 von je 2304 |

[Prüfdaten](report.json) · [Einzeltrades](trades.json) · [Lauf](https://github.com/Achi1984/meridian/actions/runs/52053263134)
