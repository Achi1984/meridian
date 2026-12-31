# QF71–79 · Beobachtung und Vorwärtsprüfung

Vorab festgelegt in #3353. Nur öffentliche GET-Abfragen, keine Schlüssel für Börsen, Orders oder Änderungen an Strategien. QF80 liegt separat in #3358.

* QF71–72 erfasst für ALGO und WLD je Markpreis und Buch sowie die drei veröffentlichten Paperstände. Jede Quelle hat eigene Anfrage-, Empfangs- und Datenzeit in UTC-Millisekunden. Ein vollständiger Satz pro Minute, frühester Start gewinnt auch bei Fehlern. Keine Ergänzung aus anderen Läufen. Das jüngste Empfangsdatum bestimmt das Höchstalter von fünf Minuten für jede Paperquelle. Marktzeit und Empfang müssen in derselben Minute liegen.
* QF73–74 speichert 20 Ebenen je Seite, Spread in Basispunkten, ganze Kontrakte, erreichbares Volumen und indikative Abweichung vom besten Preis. Feste Kontraktwerte ALGO 10 und WLD 1, Prüfbeträge 10/0,055 bzw. 100 USDT. Vor einer Vertragsänderung neu verifizieren. Tatsächlicher Fill und Slippage bleiben unbekannt.
* QF75–76 vergleicht U (einzeln) und G (ALGO zusammengefasst) ab 04.01.2027 00:00 UTC. Je 1.000 USDT, EWMA 0,94 erst nach beobachtetem Abschluss, Start nach 39 Abschlüssen. Kosten und Funding über den realisierten Ledger. Positionen vor dem Start fließen nur in die spätere Varianz ein. Keine Rückdatierung. 10 USDT offener Verlust im Portfolio oder Asset sperrt neue Belegung bis zur Glattstellung. Nur 10.080 lückenlose Minuten ergeben eine Woche. Ein Bruch sperrt die weitere durchgehende Serie, auch über Wochenwechsel. Kein Neustart mit ausgewählten Daten.
* QF77–78 trennt die beobachtete Bruttobelegung der drei Paperkonten zum Markpreis vom maximal belegten Anteil am Modelllimit. Offener Markgewinn vor Kosten, modellierter Rückgang vom Wochenhoch in USDT. Freie Margin und Liquidationsabstand bleiben ohne Kontobeleg null im JSON. Keine Aussage über die Ausführbarkeit.
* QF79 nutzt stündlich 75 Minuten mit Überlappung. GitHub kann Starts verzögern oder auslassen. Nur erste planmäßige Läufe auf main zählen. Täglicher Abruf um 03:37 UTC bis zum letzten UTC-Tagesende. history.gz enthält zuerst die exklusive Zeitgrenze, danach die ausgewählten Rohzeilen. report.json zeigt Ursachen, gültige Minuten, Lücken und Wochen. Die Artefakte bleiben jeweils 30 Tage verfügbar. Der Folgebericht übernimmt das vorige Archiv. Bei längerem Ausfall keine Rekonstruktion fehlender Werte. Die kumulative Datei benötigt mit wachsender Laufzeit Speicher und muss vor 256 MiB komprimierter Größe archiviert und partitioniert werden.

Die ALGO-Publikation erfolgt planmäßig nur alle 15 Minuten. Der heutige Datenweg kann damit keine durchgehend frische Woche belegen. Eine häufigere Abfrage allein behebt das nicht. Die Schwelle bleibt unverändert. PR, Push und manuelle Läufe prüfen jeweils eine Minute außerhalb der Wertung.

Lokal im Verzeichnis mit Python 3.11+ und curl

```sh
python3 -m unittest
python3 observe.py --minutes 5 > samples.jsonl
python3 archive.py samples.jsonl
```
