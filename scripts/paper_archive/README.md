# Öffentliche Paper-Archive · #3231

Der Zweig [paper-archive](https://github.com/Achi1984/meridian/tree/paper-archive/archive/paper-bots) ist der Datenbestand. Ein Ordner allein belegt keinen Stopp. Den Stand einer laufenden Prüfung immer anhand der gepinnten Quelle lesen. Keine Dienstzugänge, privaten Konten, Orderfunktionen oder externen Schreibrechte.

- Je Konto enthält `core/manifest.json` die Quellen und SHA-256-Werte der unveränderten Kernkopie. `gaps` benennt zum Kopierzeitpunkt fehlende Belege. Spätere Lieferungen liegen in `supplements` mit eigenen Manifesten. Das ursprüngliche Manifest bleibt bestehen.
- Grid und Scalp waren bereits deaktiviert. Der manuelle Workflow `paper-archive.yml` archiviert verfügbare Hauptzweig-Artefakte der beiden Produzenten nach Digest-, Pfad- und Inhaltsprüfung in begrenzten Paketen. Er nutzt maximal die Hälfte der stündlichen API-Kapazität, meldet fehlende oder abgelaufene Belege und überspringt bereits bestätigte ZIPs. Die Strategie selbst wird nie zum Nachladen gestartet. Historische PR-Experimente gehören nicht zum Betriebsjournal.
- Nur der Stopp der beiden Stable-Varianten ist automatisiert. Er läuft unter derselben GitHub-Concurrency-Gruppe wie der Schreiber. Vor der Quittung sind das erneute Verlusturteil für **beide** Arme, vollständige Positionsbewertung, unveränderte Quellversionen und Rücklesen aus einem neuen Git-Speicher erforderlich. Erfasst wird der letzte beobachtete Nettoverkaufswert, keine fiktive Ausführung. Der Produzent lädt keine Actions-Artefakte hoch.
- `stopped.json` enthält den Commit und das Manifest unter `snapshots/<revision>`. Der Folgejob liest diese Datei vor jeder Ausführung. Bei Leseausfall wird Stable ausgelassen und der Fehler gemeldet. Die übrigen Vergleiche laufen weiter. Der Quellsammler Spot Discovery, der Recovery-Job und alle Wächter bleiben unverändert. Kein Recovery-Ziel nennt Stable oder den gemeinsamen Runner. Nur der gemeinsame Job schreibt das Paar.
- Die übrigen Archive sind Zwischenstände. `maker_review.py`, `btc_review.py` und `runner_review.py` dokumentieren die Zuordnung der Konten zu Ereignissen, Kursen und Quellständen. Gemischte Jobs werden hier nicht stillgelegt. Vor jedem künftigen Stopp den letzten Stand erneut sichern, offene Positionen abgleichen und alle noch benötigten Belege sichern.

## Befristete Nachsicherung der BTC-Artefakte

Die rund 2.700 Treffer vor Filterung überschreiten ein einzelnes Abrufbudget. Am 31.12.2026 UTC darf ein abgeschlossener planmäßiger Lauf des vorhandenen öffentlichen Exit Monitor auf main ein weiteres Paket anstoßen. Dieser Auslöser liest keine Daten aus dem Monitor, verwendet ausschließlich Code von main und führt weder Stable noch Paperstrategien aus. Andere Tage, PRs und fremde Branches können darüber keinen Archivjob starten. Es gibt keinen neuen Cron. Manuelle Nachsicherung bleibt möglich.

Bei ausstehendem Kontingent ist ein grüner Teillauf nur der Nachweis eines technisch erfolgreichen Pakets. Maßgeblich sind die Zähler pro Bot und die Manifestprüfung. Abgewiesene IDs werden separat protokolliert und blockieren keine späteren IDs. Nach Abschluss aller Versuche führen abgelaufene oder abgewiesene ZIPs zu einem Fehler. Ein gültiger Replay ist zusätzlich anhand von `supplements/replay` zu prüfen.

## Gegenprüfung

Ein frisch ausgecheckter Datenzweig liegt im Beispiel unter `/tmp/paper-archive`. Jede Abweichung von der Dateiliste, Dateigröße oder dem SHA-256-Wert führt zum Abbruch. Die ausgegebenen Manifest-Hashes mit dem separat festgehaltenen Prüfbericht vergleichen.

```sh
python3 -m unittest discover -s scripts/paper_archive
PYTHONPATH=scripts/paper_archive python3 - <<'PY'
from pathlib import Path
from archive import verify, load
for p in sorted(Path('/tmp/paper-archive/archive/paper-bots').rglob('manifest.json')):
    m = load(p.read_bytes())
    print(p, verify(p.parent, m['bot']))
PY
```
