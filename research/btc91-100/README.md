# BTC91–100 · Bestätigt steigendes Open Interest den BTC-Ausbruch?

[Festlegung #3568](https://github.com/Achi1984/meridian/issues/3568) · [Daten](signals.csv) · [Ergebnisse](results100.csv) · [Liquidationsbeobachter](liquidations.md)

**Entscheidung** · Kein Einsatz als Pflichtfilter. Im Hauptzeitraum Januar bis November 2026 kostet die Regel 0,76 Prozentpunkte. Ohne das beste zugelassene Ereignis bleiben −0,37 %. 2024 und 2025 verbessert sich das Ergebnis, 2025 bleibt es negativ. Die alten Zeiträume waren bekannt. Diese Untersuchung ist keine unabhängige Bestätigung.

| Zeitraum | Alle Signale | OI steigt | Ohne Filter | Mit Filter | Mit Filter bei doppelten Kosten |
|---|---:|---:|---:|---:|---:|
| 2024 | 47 | 22 | +0,08 % | +1,52 % | +1,37 % |
| 2025 | 37 | 23 | −1,45 % | −0,22 % | −0,37 % |
| 2026 bis November | 37 | 21 | +0,89 % | +0,13 % | −0,01 % |

## BTC91–96 · Messung und Grenzen

1. Kalender und stärkste drei Altcoins aus [BTC81–90](../btc81-90/README.md) bleiben unverändert. 122 BTC-Ausbrüche, ein bereits dokumentierter Markpreisausfall am 26. Juni 2026. Kein Ersatz. Alle Termine haben beide OI-Werte.
2. Exakter Vergleich von sum_open_interest in BTCUSDT USD-M um 00:05 und 00:15 UTC. Gemessen wird der Kontraktbestand ohne Preisaufwertung. Nur ein strikter Anstieg lässt den Korb zu. Eine fallende Zahl unterscheidet freiwillige Schließungen und Liquidationen nicht. Das Archiv enthält keine lokale Empfangszeit. Die Verfügbarkeit des 00:15-Werts vor dem Einstieg um 00:20 ist eine Annahme.
3. Je Zeitraum und Regel separates Modellkonto mit 1 % Gesamtmargin, 3×, 72 Stunden, historischem Funding, Markpreis-Stress und 11 oder 22 Basispunkten je Seite. OI ersetzt die Taker-Bestätigung. rising=0 ist der abgelehnte Teil zur Diagnose. Keine Umkehrregel. Long und Short sind zusätzlich separat gerechnet.
4. Bei steigendem OI lagen 2026 nach 72 Stunden 9 von 21 BTC-Signalen wieder an oder hinter der Grenze. Ohne Anstieg waren es 2 von 16. Long erreichte gefiltert −0,34 %, Short +0,47 %, ohne den besten Short −0,02 %. Die Zahlen tragen keine Richtungsentscheidung.
5. Die letzte vollständige BTC-Tiefenmessung im Fenster 00:14 bis vor 00:15 UTC enthält Geld- und Briefnominal innerhalb 1 %. 117 von 121 auswertbaren Ereignissen sind abgedeckt. Das Tagesarchiv vom 18. April 2024 fehlt und drei weitere Zeitfenster enthalten kein passendes Paar. Fehlende Tiefe sperrt die separate Tiefendiagnose und verändert keinen OI-Test. Ein BTC-Buch belegt keine Altcoin-Ausführung.
6. 122 OI- und 121 Tiefenarchive mit Prüfsummen, [Bestandsliste](pins100.txt). Keine nachträglichen Schwellen. Die Fixierung der fehlenden Datei hält die Datenbasis vergleichbar.

## BTC97–100 · Direkte Gegenprobe

Die untersuchte Binance-USD-M-Archivliste bietet keine durchgehende Liquidationshistorie. Die [frei zugänglichen Monatsersten von Tardis](https://docs.tardis.dev/) treffen nur drei der 122 Signaltage. Alle drei waren Short bei fallendem OI. Bei zwei kehrte BTC nach 72 Stunden hinter die Grenze zurück. Das erlaubt keinen Gruppenvergleich.

[snapshot_totals.csv](snapshot_totals.csv) summiert Preis mal Menge der gemeldeten Käufe und Verkäufe je Tag zwischen 00:00 und vor 00:15 UTC. Börsenzeit und Empfang beim Datenanbieter müssen beide im Fenster liegen. Die Empfangszeit stammt nicht vom Meridian-Server. Am 1. August 2025 waren rund 700.983 USDT Verkaufsmeldungen sichtbar, am 1. Juli 2026 überwogen Kaufmeldungen mit rund 288.663 USDT. Das sind beobachtete Momentaufnahmen. Die [Binance-Dokumentation](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/ws-streams/market) beschreibt eine Auswahl pro Sekunde. Historische Vollständigkeit ist nicht gesichert. Kein Liquidationswert fließt in Signale oder Positionsgrößen ein.

## Wiederholung

Im Paketverzeichnis Python 3.11+ und curl. Die ersten drei Befehle benötigen die benachbarten BTC81-Dateien und öffentlichen Netzabruf bei leerem Cache.

```sh
python fetch100.py
python oi100.py
python snapshots.py
python -m unittest
```

Zehn lokale Tests. Optional check100.py mit oi_ref.py aus [Copilot #3572](https://github.com/Achi1984/meridian/pull/3572) Stand c1a07737a4a4b23c46be71bc3716baa0aa96a2d0 im PYTHONPATH. Alle 122 Messpaare stimmten überein. Kein Dienst aktiviert.
