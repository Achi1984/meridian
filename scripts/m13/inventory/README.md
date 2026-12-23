# M13.04 · Kontenübersicht

Einmaliger, rein lesender Abruf aus 19 öffentlichen GitHub-Quellen. Kein Zeitplan, keine Börsenverbindung und keine Veröffentlichung. Python 3.11+ mit Zeitzonendaten für Wien. In diesem Ordner ausführen und einen neuen privaten Pfad außerhalb des Git-Verzeichnisses wählen.

```sh
python3 -m unittest discover -s . -p 'test_collect.py'
python3 collect.py "$HOME/Meridian-Inventar-$(date -u +%Y%m%dT%H%M%SZ).csv"
```

Der Export mischt keine Konten. Gruppen sind nach Nettorendite und anschließend nach Drawdown sortiert. Startzeit, Kontomodell und Kostenabdeckung können abweichen. Fehlende Werte bleiben leer. Die Abschlussrate ist auf sieben Tage hochgerechnet, sobald ein voller Tag vorliegt. Der Drawdown folgt der jeweiligen Quelle. Für Reversal wird er nur bei übereinstimmender Equity und gleichem Beobachtungszeitpunkt aus dem Reversal-Dashboard ergänzt. Die Kosten- und Funding-Vorzeichen folgen den Quellen.

Die Übersicht enthält auch alte, vorläufige und rein beobachtende Varianten. Sie zählt keine eindeutig aktiven Bots. Bei Quellen mit offenen Positionen können Bewertungen enthalten sein. Der Zeitstand variiert pro Zeile. GitHub-Quellen decken externe Plattformen und auf Northflank gehaltene private Speicher nicht vollständig ab. Datenlücken weder durch Nullen ersetzen noch mit einem entgangenen Gewinn gleichsetzen. Quellen sind veränderlich. Bei einem Fehler in der Datenbeschaffung entsteht kein neuer Export. Rohdaten liegen nur während des Abrufs im temporären Verzeichnis.
