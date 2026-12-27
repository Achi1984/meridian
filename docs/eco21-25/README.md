# ECO21–25 · 27.12.2026 · BLOCKED

Isolierte Prüfung zu [#3031](https://github.com/Achi1984/meridian/issues/3031). Keine Strategieänderung oder Neuberechnung historischer Signale. Entwicklungsschluss 30.11.2026. Nur vorhandene Betriebsbelege aus Dezember für die Diagnose, keine 2027-Daten. Keine Aktivierung, kein Orderzugang, keine Veränderung an M19.183 oder den Bots.

## ECO21–22 · Zeit und Preis getrennt prüfen

replay.py verarbeitet ausschließlich erfundene Buchsequenzen am 1. und 2. Januar 2000. Übertragen werden nur Seite und Zeitintervalle der 22 Abschlüsse aus [ECO16–20](../eco16-20/README.md). Der ALGO-Aufruf folgt der 15-Minuten-Kerze und dem Puffer von 90 Sekunden. Der Aufruf markiert eine Untergrenze. WLD verwendet am Einstieg den Signalempfang, nicht den späteren Empfang der Einstiegskerze. Ein Signal kam erst nach deren Ende an. Ein anderer WLD-Fall mit Stop in der Einstiegskerze bleibt ungeklärt. Keine Schätzung einer Berührungszeit.

Die künstliche Entscheidung liegt 10 ms nach der Bezugszeit, die Ankunft weitere 100 ms danach. Beide Zeiten sind Testwerte. Letztes empfangenes Entscheidungsbuch und letztes Börsenbuch vor Ankunft werden getrennt bestimmt. Der Folgebeleg muss vorliegen. Drei künstliche Bewegungen je verwertbarem Ablauf, konstante Testmenge von drei Lots und ein negativer Fundingfluss von einer Testeinheit. 500 ms Frische nur für Testdaten. Keine Kalibrierung, keine Queue-Modellierung oder belegte Liquidität. Gebühren je Seite auf tatsächlich summierte Testwerte. Kein zusätzlicher pauschaler Preisabschlag neben den Testbuchpreisen. Zwei getrennte Liquiditätsproben bei unvollständiger Menge, kein Rundlaufgewinn. oracle25.py prüft mit kumulativen Mengen und binärer Suche. Die drei Buchbewegungen sind technische Tests und erhöhen die statistische Stichprobe nicht.

## ECO23 · Archiv

171 Maker108-Dateien und ältere Belege. Herkunft und Prüfsummen in archive23.py. Die Trefferdateien wurden mit [Maker108](https://github.com/Achi1984/meridian/tree/a535a0c6ad4d84aa569df05fb037066f8dabaeda/events) abgeglichen. Der nächste Kursstand wird nur zeitlich verglichen. Kein Ersatz durch zeitversetzte Kurse, Spotpreise oder Interpolation. Eine isolierte Momentaufnahme beweist weder Signalverfügbarkeit noch Ausführbarkeit.

## ECO24 · Vollkosten

Die Kostenkontrolle in costs24.py verlangt je Periode eine einheitliche Währung, eindeutige Belege, Beträge in Cent und Anteile in Basispunkten. Keine pauschale Gleichverteilung. Anteile sind über gemessene Nutzung oder dokumentierte Zurechnung einschließlich anderer Projekte zu belegen. Keine passenden Dezemberrechnungen im geprüften Meridian-Postfach. Fehlende Kosten bleiben offen. Die Matrix enthält bewusst keine fingierten Buchungen. Kein Steuer- oder Nachweis tatsächlicher Gesamtkosten.

## ECO25 · Abnahme

Für beide Modelle fehlen reale Kurspaare, bestätigte Kosten, synchroner Kapitalbedarf, externe Abnahme und unabhängiger statistischer Nachweis. Die bisherigen Hürden bleiben unverändert. Selbst ein bestandener technischer Test autorisiert keine Aktivierung.

Claude soll die Zeitordnung und negative Testfälle unabhängig rekonstruieren. Copilot soll Sequenz, Teilfüllungen und Kosten mit eigenem Code ab Rohbelegen prüfen. Die lokale Gegenprobe nutzt ausschließlich vorhandene [Claude](https://github.com/Achi1984/meridian/pull/2659)- und [Copilot](https://github.com/Achi1984/meridian/blob/6ecd6b0c057bbfd9f7313a0bb8aab90089de834c/docs/copilot-review-183/ledger.py)-Module mit geprüften Hashes. 18 synthetische ALGO-Long-Fälle mit null Funding und 7 bp, keine WLD-Abnahme. Optionale Ausführung über python3 -B references25.py PFAD_COST_DECOMPOSITION_PY PFAD_LEDGER_PY mit dem benachbarten Ordner next. Keine externen Läufe ausgelöst.

## Reproduktion

Python 3.11 oder neuer, Standardbibliothek. In end25 ausführen. Für die ersten zwei Befehle reicht dieser Ordner. Weitere Befehle benötigen die privaten Daten und Vorgängermodule aus dem Paket. Die drei Ausgaben müssen dem jeweiligen Original bytegenau entsprechen.

```sh
sha256sum -c SHA256SUMS
python3 -B -m unittest -q
python3 -B archive23.py > coverage.json
python3 -B matrix25.py > matrix.json
python3 -B report25.py > Bericht.html
```
