# Meridian ECO71–75 · Offline-Prüfung

Nur auf einer isolierten Kopie mit autorisierten Eingaben und Python ab 3.11 ausführen. In diesem Ordner liegen Prüfprogramme. Die Eingaben liegen ausschließlich im privaten Prüfpaket. Keine Dienste, Installationen oder API-Aufrufe.

Im entpackten Paket aus dem Stammverzeichnis ausführen

    (cd end75 && sha256sum -c SHA256SUMS)
    (cd supp75 && python -B add75.py)
    sha256sum -c pins75.txt
    (cd end75 && python -B -m unittest test75)
    python -B end75/verify72.py
    python -B end75/review75.py vergleich.csv
    python -B end65/references65.py

ECO71 erfasst Konten und Vergleichsrechnungen getrennt. ECO72 prüft Equity minus Startwert, realisiertes Ergebnis, offene Komponente, Vorzeichen und Herkunft der Gebühren. Ein alter Kostenauszug ist für Einzelkonten nur bei passendem Netto, gleicher Abschlusszahl und leerem Bestand zulässig. Keine unabhängige Einzelabrechnung sämtlicher Trades. Die 27 synthetischen Referenzfälle prüfen nur Rechenwege.

ECO73 verwendet bereits dokumentierte Zeitprüfungen in gate60.json und findings40.json. ECO74 und ECO75 enthalten Szenarien und eine redaktionelle Bewertung im privaten Bericht. Die HTML-Datei gilt nur für den beiliegenden Stand. Keine Jahreshochrechnung. Dezember dient ausschließlich der Betriebsprüfung. Entwicklungsstichtag 30.11.2026. Keine Aktivierung, keine Änderung von M19.183 oder Zugriff auf Beobachtungsdaten 2027.

Externe Abnahme erfordert eine unabhängige Rechnung aus Journalen, die Prüfung der Zeitstempel und einen dokumentierten Abgleich aller Differenzen. Fehlende Felder bleiben unbekannt.
