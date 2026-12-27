# Betriebsabgleich · 27.12.2026 · 17:18 Wien

Eigentümer Codex. Reine Buchungsprüfung, keine Strategieauswertung oder Aktivierung. Diese Fassung korrigiert die Bezeichnung der verpassten Intervalle und ergänzt den eingefrorenen Betriebsbericht. Für aktuelle Konten haben 11 Kosten direkt gemeldet und 14 eine aus Journalen bestätigte Aufteilung.

## Belege

- [Young](https://github.com/Achi1984/meridian/blob/7c1b2280b8822e9b293723b5de4e24404b464f94/scripts/young120/engine120.py#L229-L318) zählt ausgelassene 15-Minuten-Fenster. Je 31 Ereignisse mit zusammen 32 Fenstern, davon 31 Fenster gemeinsam. Beide Varianten blockierten dieselben neun NIGHT-Signale am Tagesvolumen von 1,90 bis 3,20 Mio. USDT unter 10 Mio. Bei acht war auch das Intervall unter 100.000. Die Zahl etwaiger Signale in den Zeitlücken bleibt unbekannt. Die nachfolgenden Läufe [52031883459](https://github.com/Achi1984/meridian/actions/runs/52031883459) und [52106994232](https://github.com/Achi1984/meridian/actions/runs/52106994232) zeigen erfolgreiche Jobs. Die Ursache der Lücken ist damit nicht geklärt.
- 71 Einzelkonto-Dateien und 76 Young-Dateien. Die Einzeljournale stammen aus früheren Checkpoints desselben Tages. Abschlusszahl, geschlossene Positionen und Netto stimmen mit dem späteren Bericht überein. Je Ein- und Ausstieg 7 bp aus Preis und Menge neu berechnet. Funding aus dem Journal als Zahlungsstrom umgerechnet. Vergleichseinträge ausgeschlossen. Die [Ergebnisse](results.txt) enthalten Konto, Abschlüsse, Kosten, Fundingzufluss mit Vorzeichen und Netto in USDT. Kein Beleg für unabhängige Signale oder echte Gebühren.
- [V12.149](https://github.com/Achi1984/meridian/blob/d14064af696ed88396d4e044a2e522be56c10d41/report.json) enthält archivierte Stundenkurse und Fundingraten. Die Prüfung verwendet nur repair.repairs[key].evidence, keine berechneten Korrekturen. Short 29.11. 01–05 UTC und Long 30.11. 01 und 09 UTC liegen außerhalb der belegten Abrechnungen. Beide Größenmodelle je Abschluss stimmen mit den gebuchten Zahlungen überein. Das ist eine Kontrolle der gespeicherten Papierdaten. Externe Kontobelege und unabhängige Abnahme fehlen.

## Lokale Reproduktion

Python 3.11+, Zeitzonendaten und lokaler Git-Objektbestand einschließlich der vermerkten Commits erforderlich. In diesem Verzeichnis die [Snapshot-Eingaben](../ops-check-20261227/README.md) als Ordner in der Variable folder bereitstellen. Keine Workflow- oder Netzwerkaufrufe.

```sh
set -eu
sha256sum -c SHA256SUMS
python3 -m unittest -v
events=$(mktemp -d)
while read -r branch commit name digest; do
  mkdir -p "$events/$branch/events"
  git show "$commit:events/$name" > "$events/$branch/events/$name"
done < sources.tsv
git show d14064af696ed88396d4e044a2e522be56c10d41:report.json | python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["repair"]))' > "$events/repair.json"
python3 reconcile.py "$folder" "$events" "$events/status.html" > "$events/check.txt"
diff -u results.txt "$events/check.txt"
```

sources.tsv enthält Branch, Commit, Dateiname und SHA-256 nach Entfernen nachgestellter Leerraumbytes. Die Verfügbarkeit früherer Git-Objekte ist nicht garantiert. Die Darstellung gilt nur für den fixierten Bericht. 2027 ist ausgeschlossen.
