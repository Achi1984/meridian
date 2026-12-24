# M14.11–15 · Long nach einem Rücksetzer

Vorabplan #2411, Gegenprüfung #2412. Forschungsstand ohne Freigabe. Keine Änderungen an Bots, keine Aufträge oder Zeitpläne. 2027 ist gesperrt.

## Historische Prüfung

In diesem Ordner python fetch.py, dann python study.py raw und python uncertainty.py raw. Tests mit python -m unittest discover und python -m unittest discover -s independent. Öffentliche Binance USD-M Monatsarchive, 575 geprüfte ZIP-Dateien. SHA256 des Manifests 94dfc8fc78c3072b016de7dfbce6ffee2d1dd25d85b856266fe9634f1e2aeb69. Der auffällige 8h-Abstand bei 4h-Funding für ENA im Juni 2026 schneidet kein Stichprobenfenster.

Januar 2025 bis November 2026. Nur Long. Signal der bestehenden Strategie auf abgeschlossenen 15m-Kerzen. Hoch mindestens 2 % über der Eröffnung vor vier Bars, rote Kerze, Schluss mindestens 0,5 % unter Hoch und Volumen mindestens 1,5-mal Median der 96 vorherigen Bars. Einstieg nächstes Open. Pro Coin 8 Stunden Abstand unabhängig von Ablehnung oder Ausstieg. Keine Fenster über Monatsgrenzen. Je 1.000 USDT nominal, keine Kapitalgrenze über Coins hinweg. Netto nach pauschal 7 Basispunkten je Seite und signiertem Funding zum Open der Abrechnungsbar, Eintritt ausgenommen, Austritt eingeschlossen. Kein Nachweis realer Ausführungen.

- fixed hält vier Stunden. filter verlangt BTC-Stundenrendite ab null und Schluss über dem unteren Viertel der Signalkerze.
- dynamic verlängert auf acht Stunden, wenn der vierte Stundenschluss über Einstieg und drittem Stundenschluss liegt. half verlängert dann nur die Hälfte. filtered kombiniert mit dem Filter.
- results.csv zeigt in USDT die Summe net und mean je ursprünglichem Signal inklusive abgelehnter Chancen. big_loss zählt Nettoverluste ab 30 USDT. dd ist der maximale Rückgang kumulierter Ergebnisse nach Einstiegszeit, kein Depot-Drawdown. stress verdoppelt nur die Ausführungskosten. ex5 entfernt die fünf besten ISO-Einstiegswochen der jeweiligen Gruppe. 2026 umfasst elf Monate.
- Nachträgliche Unsicherheitsprüfung mit 10.000 zirkulären Stichproben aus Vierwochenblöcken über alle Coins gemeinsam. 95-%-Perzentilbereich des Gesamtnettos für filtered_dynamic von −1.814 bis +5.885 USDT. Differenz zum reinen Filter von +74 bis +2.646 USDT. Keine Korrektur für Mehrfachtests. Die 101 Kalenderwochen enthalten angebrochene Randwochen.

## Übertragbarkeit und Ausführung

7 von 12 Märkten bei filtered_dynamic positiv. Ohne die fünf besten Wochen ist jede Variante negativ. Der Filter verringert vor allem die Anzahl an Trades. Der separate bekannte ENA-Verlust vom 22.12.2026 um 22.45 UTC wäre durchgelassen worden. case.json enthält die letzten sechs abgeschlossenen OKX-Kerzen vor Einstieg aus example.py. Dieser Fall floss nicht in den historischen Test ein.

maker.py erwartet einen lokalen Maker108-Snapshot mit state.json und events. Die bestehende Obergrenze von 8 bp ist strenger als die Zusatzbedingung von 10 bp. futures.py erzeugt futures.json, die einmalige Stichprobe liegt als books.json vor. Größen sind börsenspezifisch. Keine Übernahme in die Orderausführung.
