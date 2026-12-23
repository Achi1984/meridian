# Krypto vor den US-Eröffnungen

[Plan](https://github.com/Achi1984/meridian/issues/2276#issuecomment-7964667395) · [Alle Fälle](summary.csv) · [Abdeckung](coverage.csv) · [Aktienfilter](filter.md)

Keine der 384 Kombinationen erfüllt alle Bedingungen in beiden Fenstern. Die Prüfungen vergleichen Alternativen mit teils identischen Signalen und überlappenden Haltedauern. Die Zahl der Kombinationen entspricht nicht der Zahl unabhängiger Versuche. Kein Einsatz im Betrieb.

## Leseschlüssel

- Alle Uhrzeiten in New York. Step 60 verwendet 2025 und 2026 bis 21. Dezember getrennt. Step 15 verwendet 27. Oktober bis 23. November und 24. November bis 21. Dezember 2026. Die kurze Historie überschneidet sich mit der langen.
- A misst die Bewegung der Coins von Freitag 17 Uhr bis unmittelbar vor Sonntag 18 Uhr. Der Future eröffnet Sonntag um 18 Uhr, Einstieg um 18:15 bzw. 19 Uhr. B verwendet das gleiche Signal für Montag. C misst täglich vom letzten regulären US-Schluss bis 09:30. B und C steigen in der kurzen Reihe um 09:45 und stündlich um 11 Uhr ein. Der erste ganze Stundenbalken nach US-Eröffnung beginnt um 10 Uhr.
- BTCUSDT und ETHUSDT Spot von Binance Vision, NQ=F und ES=F von Yahoo. Keine identifizierten Einzelkontrakte. Näherung für Rollrisiken durch Ausschluss 8.–22. jedes Quartalsendmonats für Signalstart, Ereignis oder Ausstieg. Keine verkürzten Sitzungen am Messbeginn oder US-Ereignistag. Fehlende Referenzen oder exakte Ausstiege entfallen. Kein Auffüllen oder Verschieben, insbesondere keine Freitag-bis-Montag-Verlängerung der 24 Stunden. Coverage zählt Termine vor der Signalschwelle. Bei A und B müssen Freitag und Montag regulär sein.
- Abs ab 100 Basispunkten, rel ab 50 Basispunkten Differenz zum anderen Coin. Die relativen Signale beider Coins sind spiegelbildlich. Follow folgt dem Vorzeichen. Reverse dreht es um, wenn der Future am Ende seines ersten vollen Balkens bereits gleichgerichtet mindestens 50 Basispunkte seit dem Referenzschluss bewegt war. Referenz A Freitag 17 Uhr, B Freitag 16 Uhr, C letzter regulärer US-Schluss. Gap in events.csv misst bis zum ersten Balken-Open, bei stündlichem B/C folglich bis 10 Uhr. Gap und move zählen nicht zum Trade.
- Alle Renditen der Eröffnungsstudie sind arithmetische Mittel in Basispunkten pro Trade bezogen auf den Nominalwert. 100 bp entsprechen 1 %. Horizon in Minuten. Trim ist der Stress-Mittelwert ohne die drei besten Trades je Fenster. Mindestens 30 Trades je Seite, beide Seiten und Trim positiv unter Stress in beiden Hälften. Keine Wahl neuer Parameter aufgrund der Ergebnisse.
- Kosten je Kontrakt je Seite modelliert mit 2,50 USD inklusive Broker- und Börsenentgelten plus einem Tick (0,25 Punkte) für den Taker. NQ 20 USD, ES 50 USD je Punkt. Maker ist eine optimistische Vollausführung ohne Tickverlust, kein beobachteter Fill. Stress verdoppelt Gebühren und Tickkosten. Keine persönliche Gebührenauskunft, keine Margin-, Steuer- oder Hebelrechnung. Orientierung an [IBKR](https://www.interactivebrokers.com/support/faq/content/much-charge-futures-28229780), [Börsengebühren](https://us1.interactivebrokers.com/en/accounts/fees/CME.php), [NQ](https://www.cmegroup.com/markets/equities/nasdaq/e-mini-nasdaq-100/overview) und [ES](https://www.cmegroup.com/markets/equities/sp/e-mini-sandp500/specs.html).

## Beispiel

ETH absolut, NQ am Sonntag, 19–23 Uhr, Follow. 2025 netto +12,93 bp bei 24 Fällen, 2026 +10,57 bp bei 23. Stress ohne die besten drei +6,19 bzw. −4,87 bp. Die Korrelation der ETH-Wochenendrendite mit der Eröffnungslücke beträgt als zusätzliche Beschreibung 0,71 bzw. 0,33 bei 33 Terminen je Jahr. Sie erfasst keinen handelbaren Ertrag nach der Eröffnung.

## Reproduktion

Python 3.12. [Abruf](https://github.com/Achi1984/meridian/actions/runs/51149450009) mit Artefakt 17586465869 als opening.json entpacken. Tagesarchiv 17572037400 als original.zip bereithalten. Beide zeitlich begrenzt und mit festem Hash im Quellcode. Die CI prüft die drei Tabellen und archiviert auch events.csv mit den einzelnen Eröffnungen und ledger.csv mit den Einzelrechnungen.

```sh
python -m unittest discover -s scripts/opening -v
python scripts/opening/study.py
python scripts/opening/stock_filter.py original.zip
```
