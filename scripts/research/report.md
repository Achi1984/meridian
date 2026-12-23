# Meridian · Entscheidung vom 19. Dezember 2026

[Bestandsaufnahme](inventory.md) · [Testplan](plan.md) · [vollständige Ergebnisse](results.csv)

## Was die Verluste erklärt

- Das Cubrik-Demokonto meldete bis 12:46 Uhr Wien 11 Abschlüsse, davon zwei Gewinner und insgesamt +1.821,73 USD. Ohne den besten Gold-Short von +1.899,03 USD verbleiben −77,30 USD. Das Ergebnis des pausierten Gold-Agenten lässt sich nicht auf den aktiven CFD-Test übertragen.
- D2 hatte bei der Positionsabfrage drei gleichgerichtete Altcoin-Shorts im Minus. SOL −331,60, DOGE −496,67, XRP −415,41 USD. Zusammen −1.243,68 USD oder 96,0 % des offenen Nettoverlusts von 1.295,12 USD. Die Dashboard-Kennzahl verwendet dagegen die Summe negativer Agentenwerte aus dem jeweils letzten Ledger. Der [frühere Test eines Positionslimits](https://github.com/Achi1984/meridian/issues/2105#issuecomment-7821787911) reduzierte Drawdowns, verfehlte jedoch das Renditekriterium. Keine Regeländerung.
- MT realisierte bei der Hebelumstellung −31,98 USD. SOL/USDC fehlte danach weiterhin. Keine automatische Wiederholung. Eine Zählung alter Positionen ist möglich, das interne Limitverhalten ist nicht abschließend belegt.
- Top-100 mit Marktbreite ist der aussichtsreichste laufende Vergleich. Dieselben Regeln im nächsten Zeitraum prüfen. Das kurze Fenster ist keine unabhängige Bestätigung. Beim BTC-Compounder und WLD hängt die Rendite stark an wenigen Ausreißern. Beim 15-Minuten-MACD übersteigen die Ausführungskosten den Bruttogewinn.

## Neue Tests

Kumulierte Nettorendite und maximaler Rückgang in Prozent je eigenständigem Zeitraum. Der letzte Ausstieg erfolgt am 18.12.2026 zur UTC-Eröffnung. Das sind historische Zeitabschnitte und keine prospektiv unbekannten Marktdaten.

| Modell | 2020–22 | 2023–24 | 2025–17.12.26 | Letztes Fenster bei doppelten Kosten |
|---|---:|---:|---:|---:|
| Halten | +476,26 / −77,81 | +321,11 / −34,04 | −54,64 / −68,67 | −54,78 |
| R90 | +310,07 / −64,12 | +82,79 / −40,86 | +10,29 / −44,20 | +8,32 |
| B50 | +517,78 / −28,69 | +51,92 / −33,67 | +10,91 / −25,88 | +9,26 |

R90 scheitert 2023–24 am Rückgang. B50 besteht knapp. Sein Vorteil beim Rückgang beträgt 2023–24 nur 0,36 Prozentpunkte und verschwindet bei doppelten Kosten. Im letzten Fenster waren zwei von zehn Einzelpositionen profitabel. Von fünf gemeinsamen Einstiegen brachte einer rund 3.207 USDT bei insgesamt 1.091 USDT Gewinn. Daher ausschließlich Beobachtung. Die modellierte Montagseröffnung ist idealisiert. Intraday-Verluste können größer sein. Beide Spotmärkte sind korreliert. Keine Aussage über künftige Erträge.

## Reproduktion und Signalabgleich

Im Ordner des Berichts mit Python 3 ausführen.

```sh
python rotation.py
python b50_signal.py 2026-12-13 BTC.csv ETH.csv
```

Die CSV-Dateien enthalten je 3.000 tägliche Cubrik-Werte (UTC-Datum, Open, Close) vom 02.10.2018 bis 18.12.2026. Abfrage je Symbol über get_candles, 1D, sechs Blöcke à 500 rückwärts ab 18.12.2026. Unabhängige Nachrechnung bestätigt alle 18 Ergebniszeilen. Die separate Sonntagsprüfung stimmt an 400 Terminen mit dem Backtest überein.

Der erste Cubrik-Probelauf lieferte falsche SMA200-Werte trotz passender Schlusskurse. Die erneute Abfrage aller 400 Schlusskurse ergab exakt die historischen Eingaben. Korrekt sind BTC 69.761,5016 und ETH 2.057,53725. Der pausierte Beobachter prüft nur noch C > C50. Am 13.12. sind beide Vergleiche falsch, der zweite Test bestätigte CASH. Bei zwei positiven Vergleichen sind neue Daten und eine separate SMA-Prüfung mit dem Skript nötig. Keine laufende Synchronisierung, keine Handelsrechte.
