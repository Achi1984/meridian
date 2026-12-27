# Zusätzliche Risikoprüfung für #3032

Isolierter Entwurf. Lokal in diesem Verzeichnis mit `python -m unittest -v test_wall` prüfen. Keine Verbindung zu Handelskonten, Datenquellen, Zeitplänen oder der bisherigen Aurum-Simulation. Die Ausgabe ist ausschließlich eine Spur synthetischer Entscheidungen. Eine Reservierung ist keine Freigabe. Die unabhängige Prüfung durch Claude bleibt ausständig.

## Modell

Eine Instanz verarbeitet einen geordneten synthetischen Testtag 2026 mit leerem Startbestand. Der erste Ereigniszeitpunkt fixiert den UTC-Tag. Der erste abgeglichene Snapshot legt den Tagesanfangswert fest. Jede Änderung dieses Werts oder Wechsel des Ereignistags macht den Lauf ungültig. Ein Kurs vom Vortag sperrt weitere Erhöhungen. Der Aufrufer liefert vollständige Ereignisse in UTC und bestätigte externe Grenzen. Beträge in USD-Cent, ein Schritt entspricht einer Unze XAUUSD, nur Long. Bei Neustart muss die gesamte Ereignisfolge erneut eingelesen werden. Kein persistenter Speicher. Keine Übernahme realer Bestände, keine Gleichzeitigkeit zwischen Prozessen.

Für Erhöhungen gelten höchstens 40.000 USD nominal, 40 % des Kontostands und jede kleinere Vorgabe. Ein Überschreiten lehnt die gesamte Erhöhung ab. Der vorgelagerte Größenentwurf aus #3032 bleibt eigenständig. Der hier simulierte Zusatzfilter kann die bisherigen Grenzen niemals erweitern. Bestände und offene Erhöhungen zählen mit. Reservierte Verkäufe geben bis zur Bestätigung keinen Spielraum frei.

0,5 % Verlustbudget je Erhöhung, 3 % Tagesverlust, 15 % Rückgang und 60 Sekunden Datenalter sind allein synthetische Testannahmen. Bruttobelastung und korrelierter Stress außerhalb des Metallbestands müssen aus einem konsistenten Kontobild kommen. Für XAUUSD zählt vorsorglich der volle Nominalbetrag gegen das Gruppenlimit. Die Modellrechnung setzt bestätigte Preisgrenzen voraus. Eine Stopausführung, die tatsächliche Latenz und ein geschützter Ausstieg bei Kurssprüngen sind damit nicht nachgewiesen.

## Störungen

Geprüft sind Kurseinbruch über den gemeldeten Kontowert, veralteter Kurs, wiederholte Orderkennung, gemeldeter Stopausfall, Timeout mit späterer Ausführung, Zeitzonenfehler und Teilfüllung. Bei Sperre bleibt nur eine ausdrücklich als vom Broker garantiert gekennzeichnete Reduktion bis zum freien Bestand simulierbar. Bei widersprüchlichem Journal ist der gesamte Lauf zu verwerfen. Ein Reset im laufenden Szenario ist ausgeschlossen.

Vor einer praktischen Anwendung fehlen unter anderem unabhängige Rekonstruktion aus Rohereignissen, belastbare Datenherkunft, Wiederanlaufabgleich mit dem Broker, atomare Reservierungen, Kenntnis der tatsächlich garantierten Reduktionssemantik sowie ein eigener Nachweis für Notfallabläufe. Der Entwurf erkennt gemeldete Fehler, überwacht selbst keine Kurse und sendet weder Alarm noch Order.
