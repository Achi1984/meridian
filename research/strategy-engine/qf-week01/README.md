# QF200 · Wann ist die erste Woche vollständig?

Versuch 1, [#3987](https://github.com/Achi1984/meridian/issues/3987), Basis f7c168e7d8b8d186d8ccb43f667399bca86d8b14. QF181 aus #3936. Der Zeitenauszug snapshot.json stammt ausschließlich aus [qf200.json](https://github.com/Achi1984/meridian/actions/runs/53263915296/artifacts/18451552329). Der optionale ZIP-Abgleich prüft SHA-256 und Extraktion. Je Fall stehen Start, Bindungsenden, Freigabe, Eingang und Ausgang in UTC-ms.

Im Modulordner mit Python 3.12 ausführen

    python3 -B -m unittest
    python3 -B check.py | cmp - result.json
    python3 -B check.py /pfad/zum/original.zip

Am 02.01.2027 begrenzt WLD um 06:30 UTC den Stand der drei Journale (ALGO jeweils 06:45, Auditende 07:05). Die Teilwoche bleibt gesperrt. Alle fünf historischen Freigaben stimmen mit dem letzten Bindungsende überein und liegen vor dem jeweiligen Meldungseingang. Das liefert keine neuen Vorwärtsfälle.

Erster möglicher Abschluss 11.01.2027 00:00 UTC für 04.–10.01., sofern alle drei Fortschrittsmarken und das Auditende reichen. Die unveränderte report-Funktion erhält für die Grenzproben leere Positionslisten. Ein unabhängiger Kalender prüft die vier Zeitgrenzen im kartesischen Produkt bei −1/0/+1 ms, jeweils mit vollständigem und verkürztem Buchfenster. 162/162 Journalentscheidungen stimmen. 16 von 81 verkürzten Fenstern haben vollständige Journalzeiten. Das entspricht der Trennung in #3921. Die Journalmarke allein belegt weder vollständige Buchdaten noch lückenlose Journale. Der Aufrufer portfolio131.py lädt nur ab UTC-Tagesbeginn minus zwei Tage. Für Wochen mit Ausführungsbelegen müssen die Minuten daher separat durchgängig nachgewiesen werden. Kein Ertrag, keine Freigabe, kein geändertes Kostenmodell.
