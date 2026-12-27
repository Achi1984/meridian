# USDT/USD und passiver Vergleich · Prüfung vom 27.12.2026

**Alle drei Bereiche bleiben gesperrt.** Geprüft wurden der [eingefrorene Plan](../freeze-183/historical-plan.txt), [Quellenliste](sources.csv), [Zeitprüfung](availability.py) und Anbieterdokumentation. Keine Kursabfragen oder Kontozugriffe. Kritisch bedeutet, dass der Vergleich falsch ausfallen kann. Hoch bedeutet, dass für die Abnahme ein Nachweis fehlt.

## conversion · Kraken · kritisch

[Kraken Spot OHLC](https://docs.kraken.com/api-reference/market-data/get-ohlc-data) liefert bei `interval=60` bis zu 720 abgeschlossene Stunden plus eine offene Kerze. Letzten Eintrag ausschließen. Bei `count=0` schreibt Kraken den alten Schlusskurs fort. Eine formal frische Kerze belegt dann keinen frischen Handel.

- USDT/USD in USD je USDT. Intervallbeginn in Unix-Sekunden auf UTC-Millisekunden normieren und eine Stunde bis zum Ende addieren. Je Bewertungszeitpunkt den letzten abgeschlossenen, belegbar verfügbaren Schluss prüfen. Höchstalter eine Stunde ab Ende laut Plan. Prüfen, ob ein neuerer Schluss fehlt. Bei Nullhandel Herkunftsalter offenlegen und die Behandlung vorab klären. Keine erfundene Parität.
- **Hoch.** Öffentlicher Abruf belegt weder Archivrecht noch unveränderte Erstversion. 720 Stunden decken nur 30 Tage ab. Zeitnahe private Erstbelege, Versionsfolge und Wiederherstellung sind nachzuweisen. Umrechnung ist eine Bewertung. Reale Wechselgebühren und Spreads sind im Plan nicht separat beziffert.

## benchmark · Alpaca als Kandidat · kritisch

[Auktionen](https://docs.alpaca.markets/us/reference/stockauctions-1) akzeptieren nur SIP. Der [kostenlose Tarif](https://docs.alpaca.markets/us/docs/about-market-data-api) liefert US-Aktien in Echtzeit nur über IEX und schränkt die jüngsten 15 Minuten historisch ein. Kostenfreie zeitgerechte SIP-Abdeckung bleibt ungeklärt. Verzögerte Ausführungsbestätigung für eine vorbestimmte Auktion getrennt von der damaligen Informationslage dokumentieren.

- Für SPY, QQQ und GLD jeweils unbereinigte USD je Anteil, [Handelsplatz, Bedingung, Ereigniszeit und Preis](https://docs.alpaca.markets/us/reference/stockauctionsingle-1) gegen die damalige Primärbörse prüfen. [Handelskalender](https://docs.alpaca.markets/us/reference/legacycalendar) einschließlich verkürzter Sitzungen aus America/New_York nach UTC übertragen. Erste Eröffnung und letzter Schluss müssen eindeutig sein. Alle Seiten bis zum leeren Folgetoken sichern. `asof` ordnet Symbole zu und belegt keinen früheren Datenstand. Korrekturen getrennt speichern.
- **Kritisch.** Für die 24-Stunden-Vergleiche ab 00:15 UTC gilt laut [Statistikplan](../freeze-183/STATISTIK.md) der letzte veröffentlichte reguläre Schluss, an Schließtagen fortgeschrieben. Allein Kauf und Verkauf reichen nicht. Vollständigkeit des täglichen Schlussrasters nachweisen und Schließtage von Ausfällen trennen. Bruchteile, Drittelung und Gebühren müssen dasselbe Startbudget einhalten. Sechs Grundorders kosten zusammen 2,10 USD fix plus 3 Basispunkte je gehandeltem Betrag. Zusätzliche Wiederanlageorders separat zählen. Keine neue Kostenregel.

## actions · Alpaca als Kandidat · kritisch

[Corporate Actions](https://docs.alpaca.markets/us/reference/corporateactions-1) garantiert keine sofortige Meldung. Die Voreinstellung kann unvollständige Fälle auslassen. Sortierung nach `process_date` beweist weder Bekanntgabe noch Zahlung.

- Auch frühe Versionen mit `data_quality=all` getrennt sichern und je ID über alle Seiten abgleichen. Leere Antwort allein belegt keine Ereignisfreiheit. Ausschüttungen einschließlich Kapitalgewinnen in USD je berechtigtem Anteil, Splits als neue je alte Anteile mit Wirksamkeit dokumentieren. Mit Emittentennachweis abgleichen. Ankündigung, Ex-Tag, Bestandsstichtag, tatsächliche Verfügbarkeit und Empfang trennen. Keine doppelte Gutschrift durch rückwirkend bereinigte Preise.
- **Kritisch.** Wiederanlage erst bei Verfügbarkeit laut [Statistikplan](../freeze-183/STATISTIK.md). Exakter ausführbarer Zeitpunkt, Ausführungspreis, Behandlung kleiner Beträge unter der Fixgebühr und offener Ansprüche am Ende sind im Plan nicht eindeutig geregelt. Ohne übereinstimmende Vorabfestlegung keine unabhängige Cent-genaue Abnahme. Vergleich bleibt vor Steuern.

## Synthetische Gegenprobe und gemeinsame Abnahme

Am künstlichen Testtag akzeptierte `eligible` jeweils 05:00 UTC als Ereignis bei Stichtag 06:00, `final=True`, `primary=True`, Empfang 10 ms und Speicherung 20 ms nach Veröffentlichung. Bei `cash` lag die Veröffentlichung um 01:00, bei `fx_hour` und `opening_auction` um 05:00. Alle drei Prüfungen ergaben wahr. Die Zeitfunktion allein kann dadurch eine Vorankündigung nicht von bestätigter Gutschrift, Nullhandel nicht von frischem Handel und eine behauptete Primärbörse nicht von einer belegten unterscheiden. Der vorgelagerte Adapter muss diese Nachweise liefern. Dies ist ein Test der Schnittstellengrenze, kein Befund über reale Transaktionen.

**Hoch für alle drei Bereiche.** Private Archivierung, separat berechtigte Zweitprüfung, zulässige Aufbewahrungsdauer und Zugang ohne Zusatzkosten je Quelle schriftlich nachweisen. Erstfassungen und Änderungen mit Veröffentlichungs-, Empfangs- und Speicherzeit sowie unabhängiger Prüfsumme sichern. Fehlende Belege bleiben offen. Keine Aktivierung.
