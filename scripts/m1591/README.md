# M15.91 · Paper-Vorwärtstest M15.70 und M15.71, vorbereitet und gesperrt

25.12.2026 · Lead Claude (Chat) · Auftrag und eingefrorene Regeln: [#2517](https://github.com/Achi1984/meridian/issues/2517)

**Umgesetzt und getestet, nicht aktiv.** Einstiege ab 2027 verweigert der Code, bis in config.json released und start gesetzt sind. Das entscheidet Christoph. Kein Zeitplan, keine Orders, keine API-Schlüssel, bestehende Bots und Vorwärtstests unberührt.

## So funktioniert es
Einmal im Monat werden die fertigen öffentlichen Monatsarchive geladen und der ganze Zeitraum neu durchgerechnet. Dadurch gibt es keinen Zustand, der bei einem Neustart verloren geht oder doppelt bucht.

    python collect91.py 2026-01-01 2026-11 events.json.gz
    python replay91.py events.json.gz ORDNER

Oder den Workflow „M15 forward replay (manual)“ von Hand starten. Er ist auf GitHub erst auslösbar, wenn die Datei im Hauptzweig liegt.

**Abweichung vom Auftrag:** kein Mitschreiben von Geld- und Briefkursen in Echtzeit. Das bräuchte einen Dauerdienst. Die Stoppausführung lässt sich nachträglich aus Einzelhandelsdaten messen, siehe [M15.92](../m1592/README.md). Es ist ein Vorwärtstest der Regeln auf künftigen Archivdaten, kein Test einer Live-Ausführung.

## Generalprobe Januar bis November 2026
- 58 von 58 Signalen des Backtests stimmen in Richtung und Squeeze-Schutz überein, ohne die unten genannten Aktienkontrakte.
- 77 Trades statt 58 Signalen im bereinigten alten Bestand (dort nur bis 10.09.), weil die Bedingung „Daten bis Tag 90“ entfällt. M15.70 +391, M15.71 +267 USDT. **Keine unabhängige Bestätigung**, diese Monate waren bekannt.
- [Signale und Buchungen](rehearsal/)

## Fund: Aktienkontrakte im Bestand
Binance listet seit Januar 2026 überwiegend Kontrakte auf Aktien, ETFs und Rohstoffe. Die bisherige Ausschlussliste hatte Lücken. [Entfernt](removed.csv): zehn Signale der 507 Kontrakte (PAYP, BBX, BSP, BOT, BNC, SHAZ, PENG, GIGADEV) und zehn der 53 zurückgehaltenen, neun davon aus den 14 Einstiegen nach dem 10.09.2026. PREDICT ist ungeklärt und zählt hier als entfernt.

| Bestand | Regel | Trades | Netto | Teiljahr 2026 | Gesamtstress | Ohne beste 5 % |
|---|---|---:|---:|---:|---:|---:|
| Bisher | M15.70 | 554 | 3.211 | 139 | 31 | −41 |
| **Nur Coins** | M15.70 | 544 | 3.132 | 60 | **−42** | −120 |
| Bisher | M15.71 | 554 | 2.565 | 139 | 157 | 533 |
| **Nur Coins** | M15.71 | 544 | 2.493 | 67 | **90** | 460 |
| Bisher | M15.73 | 554 | 2.839 | 158 | 130 | 437 |
| **Nur Coins** | M15.73 | 544 | 2.765 | 84 | 62 | 364 |

**M15.70 fällt damit im Gesamtstress durch**, M15.71 und M15.73 bestehen ihn weiter. Bei den zurückgehaltenen Fällen bleiben 43 Trades (M15.70 +575, M15.71 +321, Intervalle enthalten null). Nach dem 10.09.2026 bleiben nur fünf Fälle, daraus folgt nichts. [Alle Werte](crypto_only.csv)

Quellen der Zuordnung: Ausschlussliste aus M13 und die [TradFi-Kontraktliste](https://vozeso.com/contracts/binance-tradfi-perpetuals-list/) (tradfi.txt). Gleichnamige ältere Coins (ANT, MDT) bleiben enthalten. Eine amtliche Binance-Kennzeichnung war aus dieser Umgebung nicht abrufbar.

## Reicht die Zahl neuer Coins?
Vermutlich nicht. Von Mai bis November 2026 entstanden 31 Signale, das sind rund 55 im Jahr. Bis zur spätesten Auswertung am 31.12.2028 wären das etwa 110 statt der geplanten 300 Trades. Die Aussicht auf einen Nachweis läge dann nur bei rund 47 %, selbst wenn der Backtestwert stimmt. Die Schätzung nimmt an, dass das Tempo gleich bleibt.

## Vor jedem Monatslauf
Neue Kontrakte in classes.csv als crypto oder other eintragen, möglichst vor ihrem ersten Einstiegstag. Ohne Eintrag gilt „unclassified“ und es gibt keinen Trade. Die Zuordnung darf nicht vom Ergebnis abhängen.

## Grenzen
- Ein neu verwendetes altes Kürzel wird nicht als neues Listing erkannt (Beispiel ANT).
- Vor 300 Trades zeigt report.json ab 2027 keine Ergebnisse. Die Buchungen selbst liegen trotzdem im Ordner.
- Tests: python -m unittest test91

## Codex-Prüfung
Umgesetzt: Die Sperre prüft jeden einzelnen Einstiegstag, nicht nur den angegebenen Beginn. Datenlücken nach dem Einstieg entfernen keinen Trade mehr. Die Generalprobe blieb unverändert. Die Korrekturen selbst hat Codex nicht erneut geprüft.
