# Unvollständige Reaktion am Wochenende

[Testplan](https://github.com/Achi1984/meridian/issues/2278#issuecomment-7965200682) · [Ergebnisse](summary.csv) · [Zeitabgleich](alignment.csv) · [Termine](coverage.csv) · [Nachträglicher Blick auf 19 Uhr](timing.csv)

**Ergebnis.** Keine der 64 Kombinationen ist mit dieser Datenmenge ausreichend prüfbar. Für jede werden zehn Long und zehn Short je Zeitraum verlangt. Kein Kandidat hat in beiden Zeiträumen einen positiven, berechenbaren Mittelwert bei doppelten Kosten ohne die drei besten Trades. Leere Felder sind fehlende Werte, keine Nullen.

## Was lässt sich beobachten?

- A nutzt die stündlichen NQ- und ES-Reihen aus [#2277](https://github.com/Achi1984/meridian/pull/2277) an 31 Sonntagen 2025 und 32 Sonntagen 2026 je Markt. Vier weitere Termine fehlen. Der erste Jahresabschnitt hat nach zwölf Wochenenden Vorlauf maximal 19 Termine und kann die Fallzahlhürde daher schon rechnerisch nicht erfüllen. Sieben Grundsignale auf nur vier verschiedenen Sonntagen. Die zwei BTC-Signale auf NQ brachten gegen die Restbewegung netto 37,94 und 17,41 bp, jeweils ein einziger Trade. Der Volumenfilter wählt dieselben beiden Trades aus.
- B umfasst 171 Wochenenden je Markt ab 2022 bis Dezember 2026 mit 2021 als Vorlauf. Die Zeithälften sind 2022–2024 und 2025–2026. Am Montag wird QQQ bzw. SPY von Eröffnung bis Schluss simuliert. Die Tages-Opens der Futures sind nur Näherungen. Je Markt stimmen 22 von 63 Opens exakt überein. Die Lücken zwischen Tages- und Stundenreihe unterscheiden sich bei NQ 33-mal, bei ES 22-mal um mindestens die Signalschwelle von 10 bp. Auch die Freitagsschlüsse können abweichen. Die genaue Verfügbarkeit der Tages-Open-Werte ist nicht verifiziert. B taugt daher nur als Diagnose. Kein Ersatz für fünf Jahre intraday gemessener Futures.
- Beispiel B, ETH auf Nasdaq, Gegenrichtung mit hohem Volumen. Die fünf und sechs Trades bringen je Trade +0,70 und +73,26 bp netto. Bei doppelten Kosten ohne die besten drei bleiben −118,21 und −37,58 bp. Steigendes Open Interest liefert in der entsprechenden Variante nur je drei Fälle. Relative Stärke allein führt in B bei keiner Richtung zu zwei positiven Netto-Mittelwerten.
- Alle Filter verwenden die gleichen Grundereignisse. Trades dürfen nicht über Varianten, Instrumente oder Zeiträume addiert werden.

## Methodik und Grenzen

1. Nur reguläre US-Freitage und Montage. Ausschluss, falls Freitag, Sonntag oder Montag auf den 8.–22. eines Quartalsendmonats fallen. Keine verifizierten Einzelkontrakte. New Yorker Zeit, einschließlich Zeitumstellung.
2. BTCUSDT und ETHUSDT am Binance-Spotmarkt, Freitag 17 Uhr bis Sonntag 17:45 Uhr. Quote-Volumen pro Stunde aus vollständigen 15-Minuten-Kerzen. Open Interest ist die Änderung der offenen Menge im Binance USD-M-Archiv (sum_open_interest), kein Dollarwert und keine CME-Positionierung. Letzte Messung höchstens 30 Minuten alt. Fehlende OI-Daten aktivieren keinen Filter. Alle 171 Wochenenden der B-Testjahre haben beide OI-Paare. Historische Daten enthalten keine Garantie für die damalige Veröffentlichungslatenz.
3. Pro Coin, Markt und Reihe separate Regression der Eröffnungslücke auf die Coin-Rendite mit Konstante über die letzten 26 verfügbaren früheren Wochenenden, mindestens zwölf. Der Rest ist die geschätzte abzüglich der gemessenen Lücke in Basispunkten. Nur gleichgerichtete, kleinere Lücken mit mindestens 10 bp Rest. Follow handelt in Richtung des Rests, reverse dagegen. Base ohne Filter. Relative verlangt Coin-Rendite minus Rendite des anderen Coins in Richtung des Rests, volume mehr als den Median der vorigen zwölf Wochenenden, oi einen Anstieg. Keine Filterkombination.
4. A misst die Lücke von Freitag 17 Uhr bis Sonntag 18 Uhr und handelt erst 19–23 Uhr. Der Rest kann bis zum Einstieg verschwinden. Timing ist eine nachträgliche Beschreibung ohne Änderung des Signals. B nutzt Montagssitzungs-Open gegen Freitagsschluss, handelt ausschließlich die spätere ETF-Tagessitzung. Kein Gewinn aus der Lücke. Keine Konten oder Orders.
5. Netto in bp je Trade relativ zum Nominal, 100 bp entsprechen einem Prozent. A modelliert je Seite 2,50 USD und 0,25 Punkte bei 20 USD pro Punkt NQ bzw. 50 USD ES. B modelliert 10 bp je Seite auf jeweiligen Kurs und zusätzlich 3 bp je Short. Stress verdoppelt alle Kosten. All_trim entfernt die drei besten Stresswerte gemeinsam, long_trim und short_trim getrennt als Zusatzinformation. Keine Hebel-, Margin- oder Steuerrechnung.

## Reproduktion

Python 3.12 im Repository-Stamm. Die zeitlich begrenzt verfügbaren Eingabearchive sind [Stundenreihe](https://github.com/Achi1984/meridian/actions/runs/51149450009) und [Wochenenddaten](https://github.com/Achi1984/meridian/actions/runs/51153043182). Als opening.json und source.json entpacken. panels.py prüft beide SHA-256-Werte. fetch.py dokumentiert den historischen Abruf. Ein neuer Abruf kann abweichen.

```sh
python -m unittest discover -s scripts/weekend -v
python scripts/weekend/panels.py
python scripts/weekend/beta.py
python scripts/weekend/audit.py
```

Der Lauf archiviert zusätzlich panels.csv, diagnostics.csv mit allen Prognosen und ledger.csv mit den simulierten Trades.
