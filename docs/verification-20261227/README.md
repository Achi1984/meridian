# Meridian · Prüfpaket vom 27. Dezember 2026

Codex, isolierter Arbeitsstand zu #3030–3032. Keine Aktivierung, keine Änderung an STATUS, Bots, Workflows oder Demo. Keine Strategieausführung. Keine Freigabe. Die Arbeit der Codex-Agenten ersetzt keine Abnahme durch Claude oder Copilot.

## 1 · Register und Quellen

[Register](REGISTER.md) · [Detailzeilen](trials.csv) · [Fingerabdrücke der Quellzeilen](records.csv) · [Auditfälle](audit_register.csv)

3.024 Titel gegen den früheren GitHub-Index geprüft, alle SHA-256 stimmen. [links.csv](links.csv) enthält den Quellenstand bis #3029 und fünf Lücken. body_refs_sample erfasst nur die ersten zwölf Nummernvorkommen je Beschreibung vor Deduplizierung. Für sources.py werden lokale merrefs*.json im Format Nummer → [Titel, Zustand, Verweise] erwartet. Die Kurzdateien mit Rohtext liegen nicht im Repo. [scopes.csv](scopes.csv) ordnet 1.629 aus Titeln expandierte Kennungen möglichen Plänen zu. 343 mehrdeutig, 25 ohne zugeordnetes Issue. Auch eine einzelne Fundstelle beweist keine Durchführung. Nur die beiden Auditfälle wurden hier zusätzlich von Hand dem leitenden Issue zugeordnet. Erstellzeit eines Issues belegt nicht den ursprünglichen Wortlaut. Die global wirksame Zahl der Versuche bleibt unbekannt. Alle M23-Blöcke nur dokumentiert.

## 2 · Archiv

[Übersicht](archive_manifest.json). Die 16 Originale sind gegen die Vorprüfung gepinnt. Der private Auszug enthält 568 Datenobjekte plus Prüfsummen und ausführliches Manifest. Keine Rohdaten in Git. Tagesgrenze exklusiv 01.12.2026 UTC. Drei Metrikdateien ohne Prüfsumme ausgesondert. Sechs BTC-Monatsdateien fehlen in den vorgesehenen Suchpfaden. Welche davon für eine vollständige Rekonstruktion notwendig sind, bleibt offen. 79 Metrikdateien waren unsortiert. Die Zeitprüfung verwendet sortierte Zeitwerte, die ZIPs bleiben unverändert. Tageskurse und Funding ohne festes Raster sind nicht pauschal lückenfrei. Rechte, ursprünglicher Informationsstand und unabhängige Rekonstruktion bleiben offen. Das private Archiv enthält die zugeschnittenen Daten, keine Sammlung aller ungefilterten Originale. Vorhandene Prüfer mit Originalhash dürfen nicht durch Ersetzen der Hashes umgangen werden.

## 3 · Winners Filter

[Ergebnis](screening.json). Der historische Pfad liest nur die zwei unveränderten Auditberichte. Er prüft die Prüfsummen und wertet die bereits vorliegenden Vergleiche aus. Bei RE134 sind 0 von 8 Nettosummen höher. M19.183 bleibt in beiden frühen Kostenfällen negativ. Keine historische oder künftige Freigabe möglich.

Der separate synthetische Pfad übt die Prüfung disjunkter Zeiträume, positiver Nettoerträge über der passiven Messlatte, doppelter Kosten, unabhängiger Replikation und ausreichender Signalzahl. Beispiel für Mehrfachtests ist eine konservative Bonferroni-Korrektur der einseitigen Monte-Carlo-Werte. Bei 10.000 Ziehungen beträgt der kleinstmögliche Wert 1/10001. Selbst bei null mindestens gleich guten Ziehungen wären so ab 501 Tests 5 % nicht mehr erreichbar. Das ist eine Auflösungsgrenze dieses Beispiels, keine Festlegung der Testfamilie oder neuer Parameter für 2027. Keine globale DSR-Schätzung. Eingaben zur Vorabplanung und Unabhängigkeit sind synthetische Annahmen. Auch ein fehlerfreies Beispiel liefert authorized=false.

## 4 · Risk Wall

[Modellgrenzen](WALL.md) · [Getrennte Gegenprüfung](REVIEW.md). Nur synthetische Tagesabläufe. Die vorgeschlagenen Schwellen sind keine Betriebsparameter. Claude-Prüfung aus Rohereignissen ausständig.

## Lokal prüfen

Python 3.12 mit NumPy und PyArrow gemäß Manifest. Aus diesem Ordner im vollständigen Branch ausführen.

```sh
sha256sum -c SHA256SUMS
python3 -m unittest -v
python3 independent_wall.py
python3 winners.py | diff -u screening.json -
python3 verify_cut.py "$ENTPACKTES_ARCHIV"
```

Der letzte Befehl überprüft lokal die archivierten Bytes. Frischer Aufbau in ein neues Ziel mit getrennten Originalbeständen:

```sh
python3 archive.py "$RE_DATA" "$M19_DATA" ../audit-controls-20261227/scope.txt "$NEUES_ZIEL" "$NEUE_UEBERSICHT"
diff -u archive_manifest.json "$NEUE_UEBERSICHT"
```
