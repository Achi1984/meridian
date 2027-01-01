# BTC281–290 · Rückprüfung der Short-Signale

#3839 auf #3817. Ausgangspunkt ist die rückblickende Auswahl von XRP, XLM, LINK und ADA anhand des Ergebnisses von Januar bis November 2026. Überprüft wird derselbe Kalender in den vier Vorjahren. Primärmarkt XRP. Vorwärtsprotokoll in BTC280 bleibt unverändert. Kein Eingriff in Trading, iOS oder Betrieb.

## BTC281–284 · Abdeckung

Die 486 SHA-256-Pins umfassen BTC-Tagesopens und Viertelstunden, Altcoin-Minuten, Funding und zehn ergänzende Tagesarchive. In den Monatsarchiven für XLM und XRP fehlen jeweils 26.–28. Februar und 1.–2. April 2022. gaps.py ergänzt ausschließlich fehlende Minuten aus vollständigen Tagesarchiven, prüft Überschneidungen und verwirft die temporären Monatsdateien nach der Berechnung. Keine Preisschätzung. Vollständige Zeitachsen und Fundingintervalle nach BTC280.

## BTC285–287 · Unveränderte Regel

history290.py ruft scan aus BTC280 unverändert auf. Negativer BTC-Ausbruch beim Tagesopen unter den letzten 20 Opens, fortgeschrieben ab Dezember des Vorjahres. Letztes vor dem Signal bekanntes Tagesopen höchstens SMA200. Im Altcoin Tief höchstens 98 % des Stundenopens, grüne Viertelstundenkerze, mindestens 0,5 % Erholung vom Tief, Volumen mindestens 1,5-mal Median der 96 vorherigen Bars. Der Rohtrigger reserviert 120 Minuten. Nur positives Residuum der letzten Stunde relativ zum mit 96 vorherigen Renditen geschätzten BTC-Beta. Geplanter Einstieg eine Minute nach Signal. Keine nachträglichen Markt- oder Parameterwechsel.

## BTC288–290 · Kontrolle und Ergebnis

Für alle 559.488 prüfbaren Bars inklusive Vorlauf stimmt der Rohtrigger mit Copilot #3843 bei 0e14024f18d96980fb43381adb581811fa55d414 überein. Unter 784 Short-Kandidaten nach BTC-Filter erfüllen 276 die Bedingung für das Residuum. 185 entfallen auf 2022, nur einer auf 2023. XRP liefert 40, 0, 4 und 19 Signale in chronologischer Reihenfolge. Keine vier gleich starken Jahresstichproben.

Python 3.12 mit pandas 2.2.3, numpy 2.3.5 und curl. Im Verzeichnis research/btc281-290 ausführen.

    python history290.py
    python -m unittest
    git diff --exit-code -- pins.txt short.csv

Für die unabhängige Prüfung trigger_ref.py aus #3843 über PYTHONPATH bereitstellen und ausführen.

    python -c "from history290 import run; from trigger_ref import trigger; run(trigger)"
