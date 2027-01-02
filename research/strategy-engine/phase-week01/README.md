# Sechs Phasen zwischen ME-Stichtagen

[Versuch 1 #3989](https://github.com/Achi1984/meridian/issues/3989). Alle 63 in weeks.csv registrierten Montage, je sieben tägliche Übergänge bis zum folgenden Montag. Lücken zwischen Jahresfenstern bleiben ungezählt. Je Stichtag nur die 228 abgeschlossenen UTC-Tage davor. Die Verfügbarkeit zum Tageswechsel ist eine historische Annahme.

Auf 441 Übergängen gab es 91 Phasenwechsel. Ein Vergleich der beiden Montagsphasen zeigt 36 Unterschiede. Die Differenz von 55 ist eine Zähldifferenz, keine Anzahl von Fehlentscheidungen. Zehn Wochen endeten nach Wechseln wieder in der Ausgangsphase. Genau ein Stress-Tag lag in einer Woche mit zwei stressfreien Rändern (12.10.2025 UTC in der Woche ab 06.10.). Ein Wochenvergleich allein kann damit den täglichen Stresszustand nicht absichern. Das betrifft die sechs erweiterten Phasen. Die 63 ME-Grundzustände selbst stimmen überein.

899/899 tägliche Labels mit der unabhängigen Referenz aus #3985 abgeglichen, 176 Wechsel insgesamt. Separate Zählung über zusammenhängende Folgen und Datumsauswahl bestätigt alle 63 Fenster. Gleiche Entwicklungshistorie, keine externe Prüfung dieses neuen Aggregats. Keine Handelsregel oder Ertragsaussage.

## Offline mit Python 3.12

Beide Commits müssen im lokalen Git vorhanden sein. Im Modulordner ausführen.

    mkdir -p inputs
    for f in daily.csv weeks.csv cycle.py
    do
        git show 0f2fed60cc76dbb564dc16966edb3d2295299af3:research/strategy-engine/integrated01/$f > inputs/$f
    done
    git show 3460528f0fca10c612ef859b552aa1068a678cf4:research/it3981-claude/reference.py > inputs/reference.py
    sha256sum -c inputs.sha256
    python3 -B -m unittest
    python3 -B audit.py | cmp - result.json
