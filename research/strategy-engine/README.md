# Meridian · Gemeinsame Strategieentwicklung

Zentrale Warteschlange und Verlaufsprotokoll in [#3946](https://github.com/Achi1984/meridian/issues/3946). Ein geplanter ChatGPT-Auftrag führt die Forschungszyklen aus. Das Python-Modul prüft den Ausgangsstand. Es handelt nicht und startet keine weiteren Prozesse außer lokalem git show.

## Reproduktion vom 02.01.2027

Im Modulordner mit Python ab 3.10 `python3 -m unittest` und `python3 engine.py` ausführen. Die sechs Git-Quellen aus sources.json müssen lokal als Git-Objekte vorliegen oder bytegenau unter inputs/ mit den dort genannten Kurzdateinamen liegen. Bei Bedarf PR-Heads mit git fetch origin refs/pull/NUMMER/head holen und SHA prüfen. Die Prüfsummen schützen den archivierten Vergleich. qf200.json enthält nur die benötigten Felder aus [Lauf 53263915296](https://github.com/Achi1984/meridian/actions/runs/53263915296), Artefakt 18451552329, SHA256 des vollständigen qf200.json afb1628c5ad7a67812cd98e738023fb951e239c32f483f4fadc52dff3aa268df. Folgeprüfungen in separaten Verzeichnissen speichern. Für neue QF-Berichte forward() direkt auf das vollständige JSON anwenden.

## Befunde und nächste Fragen

| Strang | Befund | Nächster Test |
|---|---|---|
| QF #3936 | Ein Vorwärtseinstieg, kein betroffener Fall, keine synchronen Paare. Überträge getrennt. | Erst bei neuem Stand vollständige Wochen und volle Tiefe prüfen. |
| Guide #3925 | PF182 kippt bei dreifachen Kosten ohne drei Spitzenbeiträge unter null. | PF173 mit identischen Ereignissen gegen die Neuberechnung abgleichen. Unterschiedliche Belegungen getrennt ausweisen. |
| WT #3924 | 597 Signalzeilen in 467 UTC-Zeitpunkten. | Gemeinsame Marktzeitpunkte und fehlende Stunden vor marktübergreifender Wertung prüfen. |
| TTF #3944 | 126 Gewichtungen decken 63 Wochen ab. | Offene Positionen und tatsächlich handelbare Bewertungszeitpunkte prüfen. |
| QT/BTC #3937 #3935 | Neun Varianten verwenden dieselben 83 Ereignisse aus 126 Signalen. 24 davon aus dem Auswahljahr. | Ausfälle zwischen Signal und Ausführung historisch zuordnen. #3817 bis zum Ablauf unangetastet lassen. |

Zeitpunkte sind keine statistisch unabhängigen Beobachtungen. Keine gemeinsame Rendite aus verschiedenen Konten. Der erste Lauf prüft Stichproben und übernimmt die publizierten Guide-Stresswerte, er berechnet keine neue Handelsregel.

## Ablauf

Vor jedem Lauf offene Reservierungen und neuere Ergebnisse prüfen. Neue vollständige QF-Daten zuerst prüfen, sonst nach obiger Reihenfolge rotieren. Je Zyklus eine freie Frage vorab reservieren, Hypothese, Kosten, Datenstand und Abbruchkriterium fixieren. Auch negative Ergebnisse und Fehlversuche je Familie mit Datenzeitraum, SHA, Testbefehl und nächster Frage in #3946 verlinken. Keine neue Variante allein wegen eines historischen Gewinns. Keine automatischen Merges oder Aktivierungen.
