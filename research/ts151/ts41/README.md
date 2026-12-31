# TS41 · Der Vorsprung hängt an wenigen Wochen

[Vorabfestlegung #3254](https://github.com/Achi1984/meridian/issues/3254) · [Regeln #3243](https://github.com/Achi1984/meridian/issues/3243) · Stand dd87c86819b10e5695acbf6078bd7f67dfb6c645 · 31.12.2026. **Prüfkriterien verfehlt. Keine Freigabe.**

Eine Hypothese, eine Rohmomentum-Kontrolle, keine Parametersuche. 53 Signale von 01.01. bis 30.12.2024, Ausführung 02.01.2024 bis 07.01.2025. Beide Konten starten mit 1.000 USD bei angenommener USDT-Parität. Dienstag 00 UTC, 25 Prozent pro Bein, zwei Long und zwei Short. 6 bp Gebühr und 5 bp Slippage je Seite auf den tatsächlichen modellierten Umsatz. Täglicher Eröffnungskurs als Ausführungsannahme, kein Orderbuch, keine Liquidationssimulation. Siehe [Modell](../README.md).

| Diagnose, mittlere Abrechnung | Residual | Roh |
|---|---:|---:|
| Ende in USD | 1.637,80 | 1.183,31 |
| Wöchentlicher maximaler Rückgang | −47,96 % | −65,64 % |
| Positive Wochen | 27 | 26 |
| Stress in USD | 1.321,55 | 938,65 |
| Ohne fünf beste Wochen in USD | 630,96 | 478,94 |

Die mittlere wöchentliche Differenz beträgt 55,74 Basispunkte. Das deskriptive 95-Prozent-Intervall reicht von −215,35 bis +326,19 Basispunkten, gepaarter zirkulärer Bootstrap, 4 Wochen, 10.000 Ziehungen, Seed 3243. Die Untergrenze und das Ergebnis ohne die fünf besten Wochen verfehlen die Vorgaben. Vier dieser fünf Wochen beginnen bereits im ersten Quartal. Das war eine historische Entwicklungsrechnung. Ältere Meridian-Versuche sind nicht als unabhängige Tests gezählt. Keine Änderung der Regeln, keine Wiederholung mit optimierten Einstellungen.

## Was beobachtet und was geschätzt wurde

- Die [Binance-Archive](https://data.binance.vision/?prefix=data/futures/um/monthly/klines/) und USD-M exchangeInfo lieferten 935 geprüfte USDT-Symbolnamen. 405 mit Monatsarchiven im Fenster. Verwendet wurden 319 Reihen mit Handelstagen aus dem zeitlich möglichen Kandidatenbestand einschließlich BTC und ETH. 123.005 Tagesbeobachtungen. Später gestartete Reihen ohne mögliche 98 Preise bis zum letzten Montag sind entbehrlich. Archivmonate, Tage und Prüfsummen in inventory.csv. Historische Symbolabdeckung ist nicht unabhängig als vollständig zertifiziert.
- Tagesdaten aus /fapi/v1/klines (1d ab 26.09.2023) und ergänzenden Monats-ZIPs. Platzhalter ohne Trades und Umsatz sind keine Ausführungspreise. Umsatz der 30 abgeschlossenen Vortage, Median mindestens 10 Mio. USDT. 130–264 auswählbare Altcoins pro Montag, insgesamt 157 ausgewählt. Tageskerzen ersetzen keine historischen Statusmeldungen oder einen Beleg für die erste handelbare Sekunde. Eine technische Vorprüfung auf unvollständiger Datenbasis diente nur zum Vorladen von Funding. Die erste Vollständigkeitsprüfung zählte bei DIA Tage nach dem letzten Signal, korrigiert vor der Abrechnung.
- 9.140 eindeutige Funding-Ereignisse der gehaltenen Positionen, Rate und UTC-Slot von /fapi/v1/fundingRate gegen 334 monatliche fundingRate-Archive abgeglichen. Millisekundenversatz unter einer Minute normalisiert. 4- bzw. 8-Stunden-Abstände, Markpreise der API. Der Datensatz deckt die ausgewählten Positionen ab. Die Kostenbelastung im Stress verdoppelt Gebühren, Slippage und positive Nettozahlungen je Position und Woche.
- 411 reguläre Beine, zwei nicht eröffnete BLZ-Beine am 24.12. nach Handelsende verbleiben in Cash. Elf erzwungene Abrechnungen bei WAVES, RNDR, UNFI, KEY, MAVIA und FTM. Keine Ersatzpositionen. Für diese Fälle war der strenge Standardlauf nicht möglich. Die separate Diagnose hält alle Wochen bei. Die [Abrechnungsmethode](https://www.binance.com/en/support/announcement/detail/4bcabddf0e81423ebca242e185bf157d) verlangt Sekundenindexwerte über 60 Minuten, ab 11.11.2024 über 30 Minuten. Verwendet wurden Minutentiefs und -hochs des Index vor 09 UTC aus indexPriceKlines, bei MAVIA aus dem Tagesarchiv. Sie begrenzen den Durchschnitt unter der Annahme vollständiger Minutenkerzen. lower und upper verwenden je Richtung die ungünstige bzw. günstige Grenze, mid deren Mitte. Die Spanne von 1.630,42 bis 1.645,21 USD bei Residual betrifft ausschließlich diese Abrechnungsunsicherheit. Keine amtlichen Einzelabrechnungen, keine garantierte Ausführung.

## Reproduktion

In diesem Ordner mit Python, pandas und NumPy `python replay.py` ausführen. Verifiziert SHA256SUMS, berechnet aus Kursen und Volumen alle Auswahlen, prüft Funding, Abrechnungsgrenzen und sämtliche Kontowerte. Mit separater Referenz [#3259](https://github.com/Achi1984/meridian/pull/3259) zusätzlich `PYTHONPATH=../../ts41-claude python replay.py --reference`. Die unabhängige Decimal-Funktion position_pnl reproduzierte alle 106 Wochenwerte auf je 1.000 USD mit maximaler Differenz unter 0,00000001 USD. Dieselben Daten und modellierten Abrechnungspreise, keine unabhängige Datenzertifizierung. [Copilot-Gegenprüfung](https://github.com/Achi1984/meridian/pull/3257).

`python luck.py` reproduziert die separate Münzwurf-Illustration mit NumPy 2.3.5. Die 28,29 Prozent betreffen mindestens 158 Treffer bei mindestens einem von 10.000 unabhängigen Versuchen. Die Zahl ist kein p-Wert für Meridian. Im historischen Erstlauf gilt das Datum der Festlegung für eine spätere Vorwärtsbewertung. Keine rückwirkende Verkettung von Gewinnern.
