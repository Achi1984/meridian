# TS01–40 · Welchen Beitrag leistet Residual Momentum?

Forschungsstand 31.12.2026 · [Vorabregeln #3243](https://github.com/Achi1984/meridian/issues/3243). Ausschließlich offline, keine Verbindung zu Bots, App, Broker oder Zeitplänen.

**Stand der Evidenz** · Kein historisches Ergebnis, kein Kandidat freigegeben. Einzige priorisierte neue Idee ist TS06 mit Rohmomentum als festem Vergleich. [Katalog und Auswahl TS01–05](catalog.md) · [Fünf weitere Modelle TS11–35](families.md). Die fünf Modelle liefern Zielgewichte und synthetische Kontrollen. Ihre Marktstudien bleiben offen. Maximal eine neue Idee je Woche gemäß AGENTS.md. Vor jedem Marktlauf Woche, Datensatz, Zeitraum, Codeversion, Kosten und auch Fehlversuche im Issue vermerken. Keine nachträgliche Auswahl günstiger Märkte oder Zeiträume.

## TS06–10 · Fester Versuchsaufbau

1. TS06 · Jeden Montag 00 UTC mindestens zehn damals liquide Altcoins einer Börse. Lineare USD-M Perps in USDT, BTC und ETH nur als Faktoren. 98 Kurse liefern 97 einfache Tagesrenditen. Ein Satz zum Signalzeitpunkt bekannter Titel je Fenster.
2. TS07 · OLS auf den ersten 90 Tagen mit Konstante, BTC, ETH und gleichgewichtetem Rest ohne Zielcoin. Die folgenden sieben Prognosefehler summieren und durch sqrt(SSE/86) der Schätzung teilen. Kontrolle ist die Summe der sieben Rohreturns. Bei Rangdefekt oder uneindeutiger Auswahl Abbruch.
3. TS08 · Dienstag 00 UTC anlegen, sieben Tage halten. Je zwei Gewinner long und Verlierer short, je 25 % des aktuellen Eigenkapitals. Beide Konten starten mit 1.000 USD bei angenommener USDT-Parität. Wöchentlich voller Ausstieg und Neueinstieg, ohne Netting.
4. TS09 · Kostenannahme je Ausführung 6 Basispunkte Gebühr und 5 Basispunkte Slippage auf den jeweiligen Umsatz. Funding mit Markpreis je Abrechnung. Stress verdoppelt Gebühren, Slippage und belastendes Funding je Position und Woche, ohne Gutschriften zu erhöhen. Long und Short sind Beiträge zum selben Konto. Keine Liquidationssimulation, kein Nachweis ausführbarer Marktpreise.
5. TS10 · Montag für Montag neu schätzen, auch 2027. Kalenderjahre nach Einstieg, Jahresberichte jeweils auf 1.000 normiert. Drawdown auf Wochenbasis. Je Konto fünf beste Wochen auf Cash setzen. Bereits untersuchte Historie bleibt Entwicklung.

## Datenvertrag und Ausführung

Python 3 mit NumPy und pandas. Im Modulverzeichnis:

```sh
python -m unittest -v
python residual.py panel.csv ERSTER_MONTAG LETZTER_MONTAG neuer_ausgabeordner
```

Datumsargumente YYYY-MM-DD einschließlich. CSV mit date,symbol,price,funding_cash,eligible. Pro UTC-Mitternacht und Symbol eine Zeile, eindeutige Basisticker inklusive BTC und ETH. price ist der handelbare Tagesanfangskurs. funding_cash ist die Summe aus Rate mal Markpreis pro Basiseinheit im Intervall (Vortag, Datum], positiv bei Zahlung durch Long. Bestätigte Null explizit, unbekannt leer. eligible ist 0 oder 1, an jedem Signaltag auch vor Listing und nach Ende explizit kennzeichnen. Keine Auswahl nach späterer Datenabdeckung. Fehlende Abrechnung eines gehaltenen Titels sperrt den Lauf, auch bei Delisting.

Vor realen Tests sind das vollständige damalige Universum, der Liquiditätsfilter, Funding-Kalender und Schlussabrechnungen extern zu belegen. Das Programm kann ausgelassene Ticker oder falsche Nullen nicht erkennen. [Reversal V1](../PERPETUAL-CROSS-SECTIONAL-REVERSAL-V1-DATA-V1-FROZEN.md) schließt beide Faktoren aus. Der zugehörige [Lauf](https://github.com/Achi1984/meridian/actions/runs/36599268166) lieferte bei Prüfung keine abrufbaren Artefakte. Keine Ersatzwerte.

## TS36–40 · Prüfung

- TS36 · [Claude #3244](https://github.com/Achi1984/meridian/issues/3244) für Gegenrechnung. Lokaler Kontrolltest per Normalgleichung. Unabhängige Marktprüfung benötigt denselben Datensatz und Code-Stand.
- TS37 · [Copilot #3246](https://github.com/Achi1984/meridian/pull/3246) für Daten und Überschneidungen. input.sha256 hält den Eingabestand fest.
- TS38 · weeks.csv enthält alle Wochen und Richtungen. paired.csv prüft dieselben Wochen beider Modelle. Ab 52 Wochen deskriptives 95-Prozent-Intervall der mittleren Nettodifferenz per zirkulärem Block-Bootstrap mit vier Wochen, 10.000 Wiederholungen und Seed 3243.
- TS39 · ranking.csv ordnet nur tatsächlich ausgewertete Konten nach Endwert. Positiver Vorsprung, positive Intervalluntergrenze und Endwert über 1.000 auch bei Stress und nach Ausschluss der besten fünf Wochen sind Voraussetzungen für weitere Prüfung. Diese Diagnose ersetzt keine unabhängige Bestätigung oder Korrektur für frühere Versuche.
- TS40 · Keine automatische Freigabe. Gemeinsame Rangliste der sechs Familien erst mit vergleichbaren geprüften Ergebnissen. Neue Bots benötigen bestandenen Backtest und Owner-Freigabe.
