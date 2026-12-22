# Meridian V12.171–175 · Paarvergleich und Marktdaten

Historische OKX-Simulation · 2026-11-27 bis 2026-12-21 exklusiv, Vergleich ab 2026-11-03. UTC, je 1.000 USDT, getrennte Konten.

## V12.172, 174 und 175 · ETH/BTC und SOL/BTC

| Regel | Vorher | Paare | Blockiert | Brutto | Kosten | Funding | Netto | Stress | Ohne 3 | DD % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Relative Stärke | -19.44 | 39 | 0 | -2.81 | 15.62 | +0.05 | -18.38 | -34.00 | -29.28 | 2.19 |
| Relative Stärke + Hürde | -19.44 | 39 | 0 | -2.81 | 15.62 | +0.05 | -18.38 | -34.00 | -29.28 | 2.19 |
| Claude | -5.59 | 32 | 0 | -3.09 | 12.82 | -0.01 | -15.91 | -28.73 | -20.99 | 2.03 |
| Claude + Hürde | -5.75 | 27 | 7 | -5.73 | 10.82 | -0.01 | -16.56 | -27.38 | -21.64 | 2.01 |
| Codex | -10.43 | 29 | 0 | -3.80 | 11.59 | -0.02 | -15.41 | -27.00 | -21.82 | 1.75 |
| Codex + Hürde | -9.27 | 24 | 7 | -10.58 | 9.60 | -0.01 | -20.19 | -29.78 | -24.26 | 2.09 |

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
| Alle | 318 | 189 | 25.19 | -23.56 | -48.75 | -43.95 |
| Kontrolle Umsatz | 318 | 189 | 25.19 | -23.56 | -48.75 | -43.95 |
| Taker-Richtung | 199 | 142 | 18.93 | -4.21 | -23.13 | -22.02 |
| Kontrolle Buch und OI | 318 | 189 | 25.19 | -23.56 | -48.75 | -43.95 |
| Taker + Buch | 64 | 57 | 7.60 | -2.28 | -9.88 | -16.10 |
| Taker + Buch + OI | 23 | 21 | 2.79 | +8.09 | +5.30 | -5.72 |

## V12.171 · Öffentliche OKX-Stichprobe

Start 2026-12-22 08:55:05 UTC · Liquidationen ok · BTC/ETH/SOL 0 · andere 3. Nur veröffentlichte Ereignisse im Messfenster, kein vollständiger Tageswert. Keine Rückübertragung in die Historie.
Bybit separat · empty · BTC/ETH/SOL 0. Fehler bedeuten fehlende Daten, leere Stichproben bedeuten keine empfangenen Ereignisse.

| Markt | OI USD | Buchanteil Bid % | Taker-Käufe % | Historische Buch- / Umsatz- / OI-Punkte |
|---|---:|---:|---:|---|
| BTC | 1433836794 | 22.7 | 82.8 | 2304 / 2304 / 2304 von je 2304 |
| ETH | 1010939519 | 54.1 | 7.2 | 2304 / 2304 / 2304 von je 2304 |
| SOL | 163100779 | 56.5 | 31.2 | 2304 / 2304 / 2304 von je 2304 |

[Prüfdaten](report.json) · [Einzeltrades](trades.json) · [Lauf](https://github.com/Achi1984/meridian/actions/runs/51015786959)
