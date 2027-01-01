# QF141–150 · Synchronisierung mit der ersten Buchaufnahme

Ergänzung zu #3413 und #3437, reserviert in #3787. Die bisherigen Studien bleiben separat. Der GitHub-Bericht QF131 erstellt mit `--sync141` zusätzlich sync141.json aus denselben Daten. Keine weiteren Marktanfragen oder Orders. Die Auswertung hat keine Wirkung auf Handelsentscheidungen.

| Teil | Prüfung |
| --- | --- |
| QF141–142 | QF91-Auswahl je UTC-Minute und Abgleich des genauen Modellempfangs mit dem vorläufigen Ausstiegsereignis |
| QF143–144 | Derselbe QF81-Lauf, dieselbe auslösende Minute, erste Aufnahme nach Startzeit. Konflikte und fehlerhafte erste Proben bleiben gesperrt |
| QF145 | Anforderung und Börsenzeit nach dem Signal, Eingang noch in derselben Minute. Median und Maximum ab Modellempfang für beidseitige Ein-Kontrakt-Proben |
| QF146–147 | Nur erste reservierte Warnung aus QF131. Volle abgerundete Kontraktzahl, Long gegen Geldseite, Short gegen Briefseite, 20 Stufen nach QF111 |
| QF148 | Separater Ausweis eines abweichenden Buchs. Auch bei gleichem Erlös keine Ersetzung eines bestehenden Vergleichs |
| QF149 | Striktes Journalpaar aus QF131 erforderlich. Exakte Reproduktion der späteren Quote aus einer eindeutigen ergänzenden Rohdatenquelle, da das Journal keinen eigenen Auslöser hat. Reguläre QF71-Bücher allein reichen dafür nicht |
| QF150 | Gebührenbereinigte Differenz früh minus spät in USDT vor Funding, je Fall. Keine Aggregation oder Wiederanlage. Technische und Vorwärtsbeobachtung getrennt |

Die Prüfung ist konservativ. Ein abgelehnter Vergleich belegt keine Unausführbarkeit. Buchpreise sind Momentaufnahmen ohne garantierte Ausführung, zusätzliche Latenz, Teilausführungen oder tatsächliche Slippage. Eine Minute ohne Signal ist kein Ausstiegsversuch. ALGO 120/240 sehen dasselbe Buch. Überlappende Berichte nicht summieren.

## Reproduktion des eingefrorenen Beispiels

manifest.json nennt für audit und runs jeweils GitHub-Lauf, Artefakt-ID und SHA-256 der ZIP-Datei. Der Stand in snapshot.json stammt vom 01.01.2027 bis 08.45 UTC einschließlich der technischen Vorgeschichte. Die Eingaben wurden vor dieser Ergänzung erfasst. Zum erneuten Ausführen die unveränderten Artefakte innerhalb ihrer Aufbewahrungsfrist als q131.zip und r<Run-ID>.zip in dasselbe lokale Verzeichnis legen. Im Modulverzeichnis zunächst `python3 -B -m unittest`, dann `python3 -B sync141.py /pfad/zum/verzeichnis`. Die Prüfsummen werden vor dem Lesen validiert.

In der technischen Phase traf eine WLD-Short-Warnung über 141 Kontrakte auf zwei zeitlich überlappende Quellen. Das ursprüngliche Buch wurde 51 ms früher angefordert als das zum Signal gehörende Buch. Beide zeigen 0,2254 USDT. Das Paar bleibt ausgeschlossen. Die Vorwärtswarnung hatte kein reserviertes Budget. Keine Parameterwahl oder Aussage über Profitabilität.
