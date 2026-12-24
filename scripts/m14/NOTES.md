# M14.01 · Qualitätsprüfung ohne Eingriff

Der Vergleich liest zwei lokale, getrennt verwahrte Inventare im [Format von M13.04](../m13/inventory/README.md). Je Gruppe und Konto wird genau eine Zeile erwartet. Ein geänderter Kontenumfang unterbricht die Auswertung. Externe Demoagenten bleiben getrennt. Nur bestehende historische Quellen und aktuelle Betriebsdaten vor 2027 verwenden.

- Datenzeitpunkte je Konto vergleichen. Ein neuer Zeitstempel allein belegt weder einen Einstieg noch einen erfolgreichen Prozesslauf.
- Differenz der Abschlusszähler auf Rücksetzungen untersuchen. Nettowerte können offene Bewertungen enthalten. Die Differenz von Startkapital, Kontowert und Netto ist nur eine Rechenkontrolle. Einzelne Felder können im ursprünglichen Export aus den anderen berechnet worden sein.
- Gebühren und Funding gelten nur bei getrennt ausgewiesenen Beträgen als separat nachvollziehbar. Fehlende Beträge bleiben unbekannt. Die Vorzeichen entsprechen der Quelle.
- Externe Demoagenten über die letzten geplanten Läufe und einzelne Werkzeugfehler prüfen. Bei einem regulären Gold-Einstieg tatsächlich ausgeführte Lots, Kontraktwert, Kurs, Nominal und Schutzorder gemeinsam abgleichen. Keine Testorder auslösen.

Im Verzeichnis scripts/m14 ausführen. Die Ausgabe enthält Kontodaten und bleibt außerhalb der Versionsverwaltung.

```sh
python quality14.py "$VORHER" "$AKTUELL"
```
