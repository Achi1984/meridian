# QF101–110 · Verzögerte Freigabe und Ausführbarkeit

Vorab #3375. Die Auswertung ist lesend. Sie verändert weder Paperkonten noch QF71, QF81, QF91 oder M19.183. Kein Börsenauftrag. Kein Parameter wurde anhand der Ergebnisse ausgewählt.

## QF101–104 · Reservierung

Ausgangspunkt ist die unveränderte Zuteilung G von QF91 einschließlich offener Positionen, EWMA 0,94. Modellkonto 1.000 USDT, Stressbetrag 10 USDT bei 5,5 Prozent, höchstens 10 / 0,055 USDT Nominal. Das Modell reserviert zum historischen Start. Eine Position gibt ihren Anteil erst **nach** dem gemeldeten Ausstieg frei. Bei fehlender Schließung bleibt die offene Reservierung bestehen. Fehlerhafte Journale stoppen den Bericht.

Gleichzeitige ALGO-120- und ALGO-240-Teile bilden ein Los. Ein noch gehaltener Teil sperrt neue Einstiege für ALGO. Dieselbe Regel gilt für WLD. Zu große gleichzeitige Anfragen werden proportional gekürzt. Ausgelassene Einstiege werden weder nachgeholt noch auf andere Signale umverteilt. Keine Neuberechnung der ursprünglichen G-Gewichte. Das Verfahren ist eine isolierte Belastungsprobe. Es bewertet keine alternative Rendite und ersetzt keine beobachtete Verlustsperre.

## QF105–106 · Eindeutigkeit und Zeit

Der Schlüssel aus Arm und Modellstart bezeichnet eine Position. Identische Wiederholungen zählen einmal, Widersprüche brechen ab. Kontobuchungen und Empfangszeiten sind getrennt. ALGO nutzt das Ende der Git-Commit-Sekunde als Näherung. WLD meldet den Empfang selbst. Ein WLD-Ausstieg ist nur auf Kerzenebene bekannt. Der Bericht unterscheidet einen Eingang vor der Ausstiegskerze, innerhalb der Kerze, nach Modellende und bei offenem Journalstand. Die zeitliche Einordnung erfolgt rückblickend und hat keinen Einfluss auf die Reservierung.

## QF107–109 · Preisprüfung

Nur für reservierte Teile. Erste Buchabfrage strikt nach Meldung in derselben UTC-Minute. Auch die Börsenzeit muss nach der Meldung liegen. Ein defektes erstes Buch wird nicht durch ein späteres ersetzt. Derselbe Basiswert mit mehreren reservierten Vorgängen in einer Meldeminute bleibt ungeklärt, um die Liquidität nicht zweimal zu verbrauchen. Exakte Kontraktzahl beim Ausstieg nur nach vollständiger Einstiegsschätzung. Keine Interpolation fehlender Bücher.

Die Stückzahl wird zum Journalpreis abgerundet. Ein ALGO-Kontrakt umfasst 10 Einheiten, WLD eine Einheit. 20 Ebenen je Seite, Kauf am Ask, Verkauf am Bid. Gebühren getrennt mit 0,07 Prozent für ALGO und 0,08 Prozent für WLD. Abweichungen zum Modellpreis enthalten Zeitverzug und Marktbewegung. Ein kompletter Buchvergleich ist kein Ausführungsbeleg. Bei Überschreitung des Bruttonominals erfolgt keine nachträgliche Verkleinerung.

Separater Techniktest je verfügbarer Minute mit dem zeitgleichen Markpreis als Größenreferenz und den bisherigen QF71-Prüfbeträgen für eine Kaufanfrage. Nur die erste Beobachtung der Minute zählt. Ausreichende Tiefe belegt keine Handelbarkeit eines historischen Signals. Ein Preis über der Nominalgrenze bedeutet nicht automatisch zu geringe Tiefe.

## QF110 · Bericht

GitHub Actions auf main bei Integration und täglich um 06:19 UTC. QF91-Journalquellen mit fixierten Revisionen und abgeschlossene geplante QF71-Läufe samt Archiv. Laufende oder fehlende Beobachtungen liefern keine Quote. Der Bericht bleibt 30 Tage als Artefakt verfügbar. PR und manueller Aufruf testen Journale ohne Archiv. Ein fehlender oder fehlerhafter Abruf kann einen Lauf scheitern lassen.

Lokaler Test mit Python 3.11+ in research/qf101

```sh
python3 -B -m unittest
python3 -B audit101.py --journal /path/to/qf91/audit.json --samples /path/to/qf71/samples.jsonl
```

sample.json enthält die verkürzte Diagnose aus den GitHub-Läufen 52968939119 und 52955096590. Bei 40 Einträgen einschließlich offener WLD-Position erhielt G zweimal bereits ursprünglich kein Nominal. Vier weitere WLD-Starts trafen auf eine unbestätigte Freigabe. Die Stressbelegung sinkt in dieser Rechnung von 11,78 auf höchstens 10 USDT. In der Sicht nach Meldungen lag sie schon zuvor bei höchstens 10 USDT. Es gab keinen gemessenen Verlust von 11,78 USDT. Keine der 75 Buchminuten fiel auf eine passende historische Meldung.
