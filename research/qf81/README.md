# QF81–90 · Unabhängige Beobachtung der Modellpositionen

Auftrag #3362. Leser für öffentliche Daten. Kein Auftrag an eine Börse, keine Kontobuchung, kein Austausch der QF71-Daten. Modellwerte haben dauerhaft `eligible_for_qf71=false`. Sie können keine Vorwärtsrendite bestätigen.

## Quellen und Zeitbezug

QF81–82 lesen drei veröffentlichte Paperstände, die öffentlichen OKX-Kerzen für zwei Instrumente, ALGO-Funding und zwei Markpreise. Jede Minute enthält Abfrage und Empfang pro Quelle, die Marktzeit der Markpreise und den ursprünglichen Paperzeitpunkt. Die Kerzen-API liefert einen Periodenbeginn und keinen separaten Zeitpunkt der letzten Aktualisierung. Eine vorläufige Kerze kann sich noch ändern. Erfasst wird nur, was beim Abruf vorliegt. Historische Übergänge tragen den Modellzeitpunkt, der Empfang des gesamten Ergebnisses bleibt gesondert erhalten.

QF83–84 prüfen für ALGO das 97-Kerzen-Prüfsiegel mit Funding und laden die unveränderten 120- und 240-Minuten-Rechenfunktionen nach SHA256-Prüfung. Das Signal stammt aus abgeschlossenen 15-Minuten-Kerzen. Die laufende Kerze liefert den modellierten Eröffnungskurs. Das vorläufige Konto wird verworfen. Unvollständige Historie oder geänderte Implementierungen sperren die Berechnung.

QF85 prüft WLD gegen die letzten 48 abgeschlossenen 30-Minuten-Kerzen und den letzten Schlusskurs. Ausbruch, Umkehr, Zeitablauf, Stop und Ziel folgen der Baseline. Bei Doppelberührung gilt der Stop zuerst. Intrabar-Ereignisse sind vorläufig. Eröffnungskurs mit unverändertem Modellaufschlag. Keine Schätzung von WLD-Funding oder Nettoertrag.

## Prüfung und Grenzen

QF86 summiert Marktwert und offene Kursbewegung vor Kosten über die drei Modellpositionen. Die Summen enthalten beide ALGO-Arme und sind kein gemeinsames Handelskonto. Keine Aussage über freie Margin oder Ausführbarkeit.

QF87 vergleicht den letzten Minutenschnappschuss vor jeder Kerzengrenze mit der ersten später erfassten passenden Veröffentlichung. Geprüft werden Richtung, Einstiegszeit, Einstiegspreis, Menge und Zahl der Abschlüsse. Ein Ereignis in den verbleibenden Sekunden kann zu einer Abweichung führen. Eine übersprungene Veröffentlichung bleibt offen. Ein Vergleich ersetzt keine Minute. Es gibt keine nachträgliche Auswahl des besser passenden Werts.

QF88–89 markieren fehlende und fehlerhafte Minuten getrennt. Bei Überlappungen gilt der früheste Satz einschließlich Fehlern. Erfolgreiche Modellminuten und alte Originalstände können gleichzeitig auftreten. Freigabe und Rendite bleiben gesperrt. Die Schwelle von fünf Minuten und 10.080 lückenlose Minuten pro Woche aus QF71 bleiben dort unverändert.

QF90 läuft unabhängig von QF71. Stündlich ab Minute 21 sind jeweils 75 Beobachtungen vorgesehen. GitHub kann Starts verschieben oder auslassen. Um 03:47 UTC vergleicht ein zweiter Job die letzten zwei vollständigen UTC-Tage, damit auch der Tageswechsel geprüft wird. Nur abgeschlossene planmäßige Erstläufe auf main zählen. Rohprotokoll der Beobachtungen und Berichte bleiben 30 Tage als Artefakte erhalten. Vollständige Quelldateien und historische Kerzen werden nicht separat archiviert, nur Prüfsummen, Basispositionen, Ereignisse und die laufende Kerze. PR, Push und manuelle Läufe prüfen eine Minute außerhalb des Tagesvergleichs.

## Lokal mit Python 3.11+ und curl

Im Verzeichnis research/qf81 ausführen.

```sh
python3 -B -m unittest
python3 -B shadow.py --minutes 5 > shadow.jsonl
python3 -B report.py shadow.jsonl
```
