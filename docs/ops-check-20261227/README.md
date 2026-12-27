# Meridian · Kontenabgleich am 27.12.2026 um 17:18 Uhr Wien

Einmalige Betriebskontrolle für den eingefrorenen Bericht aus v12-winners140. Die Dezemberstände sind ausschließlich Betriebsdaten. Keine Entwicklung von Handelsregeln, kein Zugriff auf laufende Prozesse. Der Abgleich ist von der Rohdatenprüfung in #3031 getrennt.

## Reproduktion mit Python 3.11+ und Zeitzonendaten

Die unveränderten Bytes aus dem Git-Objektspeicher werden lokal vorausgesetzt. Bericht als report.json und je source_blob_sha eine Datei blobs/ID im selben Eingabeordner. Die Verfügbarkeit dieser Objekte auf dem Server ist nicht garantiert. Beispiel bei vorhandenem lokalem Git-Objektbestand im Repository und Ausführung in diesem Verzeichnis.

```sh
set -eu
sha256sum -c SHA256SUMS
python3 -m unittest -v
folder=$(mktemp -d)
mkdir "$folder/blobs"
git cat-file blob 84d5918928db770eaac7785bb45d102e8b037dfa > "$folder/report.json"
python3 -c 'import json,sys; w=json.load(open(sys.argv[1])); print(*sorted({r["source_blob_sha"] for r in w["accounts"]+w["legacy"]}),sep="\n")' "$folder/report.json" > "$folder/ids"
while read -r id; do git cat-file blob "$id" > "$folder/blobs/$id"; done < "$folder/ids"
python3 check.py "$folder" "$folder/status.html"
```

Der fest hinterlegte Bericht begrenzt die Auswertung auf genau diesen Stand. Die Texte der Übersicht beziehen sich darauf. Beim Wechsel der Daten wäre eine neue Prüfung erforderlich.

## Umfang

28 Quellobjekte und Bericht anhand der Git-IDs geprüft. Für 20 Paperkonten und 5 Vorwärtstests stimmten Startwert, Kontowert, Nettosaldo, Beobachtungszeit und Positionszahlen überein. Toleranz unter 0,0000001 USDT. 11 mit Kostenaufteilung, davon vier MR mit signiertem Funding aus den Positionsdaten. 14 ohne separate Kosten. Für sieben Altvergleiche nur Integrität und Plausibilität der gemeldeten Abdeckung. Bei beiden BTC-Short-Konten sind jeweils 11/12 Abschlüsse abgedeckt, bei beiden Long-Konten 0/1.

Ein Kontostand belegt weder Signalerfassung noch korrekte Börsenausführung. Die Zeitbewertung fresh stammt aus dem Quellbericht. Die Git-ID bindet Dateiinhalte, belegt aber weder ursprünglichen Abrufzeitpunkt noch Herkunft. Keine unabhängige Abnahme, kein Leistungsranking und keine Aktivierung.
