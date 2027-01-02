# Wiederanlauf über zwei Tagesgrenzen

[Versuch 1 #3993](https://github.com/Achi1984/meridian/issues/3993) am unveränderten [cycle.py aus #3986](https://github.com/Achi1984/meridian/blob/0f2fed60cc76dbb564dc16966edb3d2295299af3/research/strategy-engine/integrated01/cycle.py).

**Eine konsistente Historie über Tagesgrenzen ist durch das Journal allein nicht belegt.** Die ersten beiden 228-Tage-Fenster teilen 227 Tageswerte. Je Versuch wird der erste Zustand geschrieben und die SQLite-Verbindung geschlossen. Nach erneutem Öffnen ändert sich genau einer der gemeinsamen Schlusskurse um einen Cent. Beide Eingaben werden als separat bestätigt vorausgesetzt. Ein drittes Öffnen kontrolliert die gespeicherten Schlüssel.

Alle 227 revidierten Folgen wurden als observed gespeichert. Die unabhängige Zuordnung nach UTC-Zeit und der direkte Vergleich der überlappenden Zeilen erkennen alle 227 Abweichungen. Die unveränderte Folge wird erwartungsgemäß angenommen. Eine Änderung am selben Stichtag erzeugt conflicting_history. Der Schlüssel aus Modell und Stichtag trennt diese beiden Fälle. Alle 229 Folgeentscheidungen sperren weiterhin neue Einstiege. Es wurde weder ein realer Datenfehler beobachtet noch ein Handel ausgelöst.

Vor einer Verwendung als konsistente Mehrtageshistorie sollte eine getrennte Offline-Prüfung beim Neustart den gemeinsamen Abschnitt aus der zuletzt bestätigten Quelle vergleichen. Ziel sind null unbemerkte Revisionen und unveränderte Annahme der Kontrollfolge. Bei fehlendem Vortag den Nachweis offen lassen. Die Tests hier dokumentieren das Verhalten des festgehaltenen Commits. Sie ändern das reservierte Modul nicht.

## Reproduktion mit Python 3.12

Im Modulordner mit lokal vorhandenem Commit ausführen.

    mkdir -p inputs
    for f in daily.csv cycle.py
    do
        git show 0f2fed60cc76dbb564dc16966edb3d2295299af3:research/strategy-engine/integrated01/$f > inputs/$f
    done
    sha256sum -c inputs.sha256
    python3 -B -m unittest
    python3 -B replay.py | cmp - result.json
