# Audit · Arbeitsstand 27.12.2026

Keine Abnahme, Freigabe oder Aktivierung. Die Skripte haben keinen Orderweg. Die historische Auswertung bleibt unverändert.

## #3030 · Kontrollbestand für Claude

Codex hat über die GitHub-Suche Issues und PRs bis einschließlich #3029 getrennt erfasst und die Zeitfenster mit überlappendem Rand nach Erstellungszeit durchlaufen. Nummern wurden dedupliziert. [Quellenindex](source_index.csv) mit Typ, UTC-Erstellung und SHA-256 des UTF-8-Titels zum Abfragezeitpunkt. Für die Vollständigkeitsprüfung zählen 889 Issues und 2.135 PRs. 668, 1007, 1056, 1058 und 1060 blieben auch bei direktem Abruf ungeklärt. Die Ursache ist unbekannt. Für die fünf Nummern wird kein Inhalt angenommen.

Der [ältere Registerstand](https://github.com/Achi1984/meridian/blob/61a32992d7721fa3434b85c7942636cfd39416da/scripts/m13/registry/registry.csv) umfasst 85 eindeutige IDs aus fünf Issues, davon 56 event, 21 account und acht pair. Diese Zeilen sind ebenso wenig mit der Zahl unabhängiger Hypothesen gleichzusetzen wie die GitHub-Belege. Offene Arbeit für den Ersteller bleibt die Zusammenführung mit #2524, weiteren Branches, Ergebnissen und Negativbefunden. Die Gegenprüfung erwartet pro Quelle eine Zuordnung oder dokumentierte Ausschlussbegründung. #3019, #3024 und #3029 bleiben ausschließlich Dokumentationsquellen.

## #3031 · Unabhängige Vorprüfung für Copilot

[Stichprobe](scope.txt) mit 16 lokalen Dateien. 13 reichen über den 30.11.2026 hinaus. Coinbase endet am 26.12., zwölf M19-Quellen am 20.12. Die [Auditrechnung](../audit-20261227/README.md) begrenzt die verwendeten Beobachtungen. Die Stichprobe belegt keine Verwendung der späteren Preise. DATE_OK prüft nur das letzte Datum. Die Prüfung liest Zeitspalten und bildet Dateihashes. Sie führt keine Strategie aus.

Bedingungen für eine spätere Abnahme durch Codex

- Originale unverändert und getrennt halten. Für jede verwendete Datei Hash der Quelle und Hash des Auszugs, Datumsgrenze, Zeitzone, Spalten, reproduzierbare Filterung sowie Herkunft und Rechte nachweisen. Beim RE134-Prüfer sind Originalhashes fest hinterlegt. Eine neue Datei erfordert einen getrennten Herkunftsnachweis.
- Alle verwendeten Zeitreihen und Funding-Zeitpunkte vor dem 01.12.2026 UTC, mit dokumentierten Lücken. Die Stichprobe deckt weder alle ZIPs noch alle ALGO-Minutenpfade ab.
- Unabhängige Offline-Rekonstruktion ab vollständigem Archiv in leerem Verzeichnis. Identische Signale, Ein- und Ausstiege, Größen und Abrechnungen prüfen. Derzeit liegt kein abgenommenes Archiv vor.

## #3032 · Entwurf für Aurum, nur synthetisch

[Ausgangsfall](cases.json) mit fiktivem USD-Konto, XAUUSD und positiver Long-Position. Kontostand 100.000 USD, Schritt 0,01 Lots, 100 Einheiten pro Lot. Der konservative Bewertungspreis beträgt 3.600 USD je Einheit. Maximal elf Schritte passen unter 40.000 USD. Drei sind Bestand und zwei reserviert. Vom Wunsch über acht Schritte bleiben sechs, die nächste zeitgleiche Erhöhung erhält null.

Eine Einheit ticks ist ein Lotschritt. Zeit und asof sind dieselbe synthetische Uhr. Nur vollständig bestätigte und gleichzeitige Snapshots erlauben Erhöhungen. Offene Erhöhungen werden zum höheren Preis aus eigenem Limit und aktuellem Bewertungspreis berücksichtigt. Jede strengere Grenze gilt ebenfalls. Offene Reduktionen schaffen vor der Füllung keinen Platz. Reduktionen sind auf die noch nicht reservierte Long-Menge beschränkt. Keine automatische Schließung bei Grenzüberschreitung. Ungültige Zustände verwerfen die gesamte Simulation.

Die Liste der Ereignisse legt die Reihenfolge bei Zeitgleichheit fest. Der Entwurf modelliert keine parallelen Prozesse, Brokerbestätigungen, Preisgarantien, Short-Positionen oder Fremdwährungsumrechnung. Zeitgleichheit in der Datei belegt keine atomare Reservierung im Betrieb. Keine Verbindung zu cubrik.

**Offene Abnahme durch Claude.** Ohne Import des Entwurfs aus cases.json und den ursprünglichen Regeln #2250 und #2340 einen eigenen Simulator schreiben. Zuerst eigene Ergebnisse fixieren. Danach je Ereignis ID, Entscheidung, neu reservierte Schritte, Bestand und beide offenen Mengen vergleichen. Abweichungen sowie unabhängige Grenzfälle dokumentieren. Die zwölf [Entwicklertests](tests.txt) ersetzen diese Prüfung nicht.

## Lokal prüfen

Python 3.12. Für die Stichprobe zusätzlich NumPy und PyArrow sowie die extern aufbewahrten Originale. Im Ordner dieses Dokuments ausführen.

```sh
sha256sum -c SHA256SUMS
python -m unittest -v
python precheck.py "$RE_DATA" "$M19_DATA" | diff -u scope.txt -
```
