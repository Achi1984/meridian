# Zuordnung zum Versuchsregister · 27.12.2026

[map.csv](map.csv) verknüpft die 1.629 bisherigen Titelkennungen mit führenden Arbeitspaketen, Referenzaufträgen, weiteren Issues und PRs. Die 343 mehrdeutigen Titel wurden anhand der Paketgrenzen aufgelöst. Unter den 25 früheren Lücken konnten MA04 über #2527 und MA07–08 über #2526 ergänzt werden. 20 haben nur PR-Belege und MA03 sowie MA05 nur den Bereichstitel von #2528. #2165 ist ein Referenztest für LS15–17 und LS20, kein ursprünglicher Plan. MA09 ist ebenfalls ein Prüfauftrag.

14 Ergänzungen aus anderer Schreibweise oder Beschreibung umfassen LS07, LS09, MR03.1–03.2, MR04–06, M-LS15–18 und OS01–03. Die separate Maker-Reihe aus #2167 bleibt getrennt von #2166. Insgesamt sind 1.605 von 1.643 Dokumentationskennungen Arbeitspaketen zugeordnet. 35 haben nur PR-Belege, zwei nur Bereichstitel und eine nur einen Prüfauftrag. Fehlende Originalpläne bleiben offen. Frühere V12-Arbeiten und nicht nummerierte Hypothesen sind hier nicht vollständig einzeln erfasst.

[map_sources.csv](map_sources.csv) enthält Metadaten aller 870 GitHub-Issues und PRs #2160–3029 mit SHA-256 der UTF-8-Beschreibung. Titelprüfsummen und Erstellzeit wurden gegen den früheren GitHub-Index geprüft. Die Datei enthält keine vollständigen Texte. role=task kennzeichnet Titel mit Claude oder Copilot sowie #2165, keine bestätigte Ausführung. Alle anderen Quellen sind Referenzen. Issue-Zeitpunkte belegen keinen unveränderten Vorabplan. Die Zuordnung enthält keine Aussage zur tatsächlichen Durchführung, zum Ergebnis oder zur Anzahl unabhängiger Versuche.

Die Bereichstabelle LEADS ist im Code explizit hinterlegt. #2778 belässt RE26–35 bei #2777. Die Nachtaufträge sind Querverweise beim jeweiligen Hauptpaket. #2884 führt RE134, #2887 stellt den Rechenvergleich und #2975 verwendet das Ergebnis später. M19.183 gehört zu #2751 und #2752 enthält die Gewichtsgegenprüfung.

Reproduktion im Paket mit Python 3 und der vorherigen scopes.csv als erstem Argument.

```sh
python3 map_scopes.py ../verification-20261227/scopes.csv /tmp/meridian-map.csv
diff -u map.csv /tmp/meridian-map.csv
python3 -m unittest -v test_map_scopes
```

Der optionale Neuimport verwendet in dieser Reihenfolge source_index.csv, einen Ordner mit mermap_*.json, den Zielpfad map_sources.csv und scopes.csv. Jede JSON-Datei enthält Listen mit Nummer, Titel, Beschreibung, created_at und updated_at aus der GitHub-Suche. Nachträglich geänderte Beschreibungen ändern die Prüfsumme. Keine Neuberechnung historischer Strategien oder Zugriffe auf Daten des Jahres 2027.
