# Betriebsprüfung · 27.12.2026 · 17:18 Wien

Codex · isolierte Fortsetzung des [Kontenabgleichs](../ledger-check-20261227/README.md). STATUS unverändert. Kein Eingriff in Ausführung, Regeln, Zeitplan, Konten oder Entwicklungssperre. Keine automatische Zustellung. Die Prüfungen laufen beim lokalen Aufruf. Ein Widerspruch beendet den Lauf mit Fehlerstatus. Festgestellte Young-Lücken werden separat auf stderr gemeldet.

## Zeitfenster

[jobs.tsv](jobs.tsv) enthält zu den 32 betroffenen GitHub-Läufen je Variante Run-ID, Variante, Job-ID, Status, ersten Logzeitpunkt, Kommandozeile launch120.py und erste Nachbereitung in UTC. Alle 64 Jobs waren erfolgreich. Für alle 62 protokollierten Lückenereignisse stimmt die aus der Kommandozeit abgeleitete Viertelstunde mit dem gespeicherten Ende überein. Je Variante 31 Ereignisse mit 32 Intervallen. Am 27.12. um 00:30 UTC umfasst ein Ereignis zwei Intervalle. 31 Intervalle fehlen gemeinsam. An allen sechs Tagen fehlen 00:00, 02:00 und 06:00 UTC bei beiden.

[Checkpoints](checkpoints.tsv) mit Variante, Run-ID, gespeichertem Stand und Git-Commit belegen die zwei einseitigen Fälle. Am [25.12.](https://github.com/Achi1984/meridian/actions/runs/51753610161) stehen 08:15:22 und 08:15:34 UTC im Log, der Stand war 08:00 bei Fixed und 08:15 bei Adaptive. Am [27.12.](https://github.com/Achi1984/meridian/actions/runs/52106994232) lief es umgekehrt. Die [Zeitwahl](https://github.com/Achi1984/meridian/blob/7c1b2280b8822e9b293723b5de4e24404b464f94/scripts/young120/launch120.py#L41-L43) zieht vor dem Abrunden 30 Sekunden von der Börsenzeit ab. Bei Sprüngen protokolliert die Engine die fehlenden Fenster und prüft nur das jüngste für Einstiege. Logzeit ist kein exakter Nachweis der Börsenzeit. Die Verteilung spricht für gemeinsame Zeitprobleme. Die genaue Ursache vor dem Jobstart bleibt offen. Kein Nachholen von Trades.

## Kosten

Positives Funding ist Zufluss. Gebühren werden positiv ausgewiesen. Netto entspricht Brutto minus Gebühren plus Funding. 14 Einzelkonten über die bestehende Journalprüfung. Zwei Körbe mit 17 Abschlüssen, Maker mit 22 Abschlüssen und 37 Fundingereignissen aus 141 zusätzlichen Dateien. Deren Manifest erfasst die für Buchungen relevanten Dateien früherer Checkpoints, nicht alle Blockierungen. Maker prüft Zuordnung, Menge, Mindestwartezeit, Teilfüllungen, Gebühren, Funding und Ausstiege. Vier MR-Konten mit fünf offenen Bewertungen inklusive Ausstiegsreserve. Vier Konten ohne Position oder Abschluss. Keine Aggregation, keine echten Ausführungsbelege. Der Abgleich kann fehlende Börsenereignisse außerhalb der Journale nicht ausschließen.

## Reproduktion

Im vorigen Ordner die [Eingaben](../ledger-check-20261227/README.md) in folder und events vorbereiten. Anschließend aus diesem Verzeichnis mit demselben lokalen Git-Objektbestand ausführen.

```sh
set -eu
sha256sum -c SHA256SUMS
python3 -m unittest -v
while read -r branch commit name digest; do
  mkdir -p "$events/$branch/events"
  git show "$commit:events/$name" > "$events/$branch/events/$name"
done < events.tsv
python3 monitor.py "$folder" "$events" > "$events/costs.csv"
python3 view.py "$folder" "$events" > "$events/overview.html"
```

Der Text der Ansicht gilt nur für den fixierten Bericht. Sechs synthetische Tests ergänzen die sechs früheren Journaltests. Unabhängige Prüfung und jede Aktivierung bleiben offen.
