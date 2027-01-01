# WT01–30 · Methode und Reproduktion

[Prüfplan vor Auswertung](https://github.com/Achi1984/meridian/issues/3724) · [WT36](../wt36/README.md). Datenauswertung, keine Handelsanbindung. Kapital 150 USDT je Rechnung.

## Prüfungen

| WT | Prüfung |
|---|---|
| 01–05 | USD-M-Monatsarchive mit SHA-256, 15m-Raster, Fundingtermine, Datenlücken und unabhängige Basisrechnung |
| 06–10 | 20 oder 96 vorherige Kerzen, zweiter Schluss über bzw. unter derselben Marke, SL vor TP bei Konflikt, Gaps zum Open |
| 11–15 | BTC-Richtung über 1 h, zusätzlich 24 h, Short-only mit neuen Einstiegsmöglichkeiten, ältere Stichprobe und Kontrolle für identisches Coin-Universum |
| 16–20 | Aggressives Kauf-/Verkaufsvolumen, OI über 1 h mit 15 min Verzögerung, direkt gemeldete Liquidationen, Zeitstempel und Abdeckung |
| 21–25 | 1 % Stopprisiko vor Kosten, Volatilität, halber Einsatz nach Verlust bis Gewinn, konstant 100 USDT nominal, 20-facher effektiver Einsatz als Stresstest |
| 26–30 | Sieben Regelfunktionen, unabhängiger Abgleich, doppelte Kosten, Weglassen der drei besten Einstiegstage, 36h-Blöcke und Monatsdiagnose |

Die sieben Funktionen scan, levels, volume, trend, pressure, size und execute ersetzen die im Post nicht veröffentlichte KI-Entscheidung durch feste Regeln. Für alle Varianten gilt der nächste Eröffnungskurs nach dem Signal. Bei confirm wird eine weitere Kerze abgewartet. Die ursprüngliche Volumen- und BTC-Bedingung gilt am ersten Schluss. Keine Mehrfachposition. Bei Gleichstand im Volumenverhältnis alphabetische Auswahl.

Jede Zeile verändert nur eine Bedingung gegenüber base. short kann neue Trades an zuvor durch Longs belegten Zeiten annehmen. vol multipliziert den Einsatz mit höchstens 1 und sonst Median der 96 vorherigen relativen Kerzenspannen geteilt durch den Mittelwert der letzten vier. half halbiert nach einem negativen Nettoabschluss bis zum nächsten Gewinn. fixed ist ein rechnerischer Vergleich ohne Wiederanlage und ohne Marginmodell. Keine Kombination nach Ergebnis. Die zusätzliche late_pair-Zeile ist eine nachträgliche Kontrolle für die Marktauswahl.

## Lesen der CSV

- Einfache Kosten sind 5 bp Gebühr und 2 bp Slippage je Seite auf den jeweiligen Umsatz, doppelte Kosten 14 bp je Seite. Funding im Futures-Test ab dem ersten Termin nach dem Einstieg bis einschließlich des Ausstiegsbalkenbeginns. Open als Näherung für den Markpreis. Positive Sätze belasten Longs. Bei fehlendem Termin bleibt die Position bis zum Ausstieg blockierend, die Abrechnung entfällt. excluded zählt diese Fälle. funding_paid ist positiv bei Nettokosten.
- balance, double_cost und omit_best3_days sind jeweils eigene Endstände. drawdown_pct berücksichtigt nur Abschlüsse. Die besten drei UTC-Einstiegstage werden nach einzeln simuliertem Tagesergebnis bestimmt, deren Trades ohne Nachbesetzung entfernt. months isoliert die Einstiegskohorten ab jeweils 150. Die Auslassung ist ein Stresstest mit Rückschau.
- Die Spalten ab blocks bis balance20 gehören zum aggressiven Modell. Blöcke starten unabhängig mit 150 und bewerten offene Positionen am letzten Schluss. Nur volle Blöcke. balance20 ist die durchgehende Rechnung. fixed ist für diesen Hebel ausgelassen. Mindestgrößen, Liquidationsschwellen, Rundung, Latenz, Teilausführungen und Marktimpact fehlen. Nahe null ist wirtschaftlich ein Totalausfall. 20× effektives Nominal entsprechen bei 25× Hebel 80 % Margin vor Anpassung der Größe.
- flow prüft den Taker-Anteil in Handelsrichtung über 50 %. oi verlangt zwei belegte Beobachtungen. liq verlangt positives erzwungenes Nettokaufvolumen für Longs und negatives für Shorts. Nur erster UTC-Tag pro Monat aus Tardis, nur Meldungen im selben Zeitbalken empfangen. Fehlende Meldungen sind unbekannt. Die geringe Abdeckung erlaubt keinen gleichwertigen Jahresvergleich.
- Historische Entwicklungsdaten mit überlappenden Teilperioden. Kein unabhängiger Profitabilitätsnachweis. Ein nachträglich bester Wert aus mehreren Tests ist selektionsverzerrt.

## Ausführen

Python 3.11+ aus research/wt30. Der Test benötigt die vorhandenen Ordner research/wt36, scripts/basket96 und scripts/lab102. Keine Schlüssel. Ausgabe comparison.csv vor dem zweiten Aufruf umbenennen.

    python -m unittest discover
    python study.py data
    WT_OI=1 python study.py futures

Für Cubrik 15m-Kerzen wie in WT36 abrufen, jeweils 500 bis einschließlich 31.12.2026 und dann in 5-Tages-Schritten rückwärts bis 04.07.2026 für BTC, SOL, SUI und bis 02.10.2026 für HYPE. early umfasst 04.07.–01.10.2026, late_pair und late 02.10.–30.12.2026. Cubrik ohne Funding und ohne garantierte Perpetual-Zuordnung. Die Dateinamen beginnen mit dem Basissymbol. Der Futures-Test nutzt 97 Vorlaufkerzen ab 30.11.2025 UTC, erster möglicher Einstieg 01.12.2025 00:15, Ende vor 01.12.2026. pre endet vor 01.10.2026. Die Analyse mit OI benötigt zusätzlich Tagesarchive.
