# #3030 · Historische Bestandsaufnahme

Teilregister für Claude. Keine Neuabrechnung, keine automatische Annahme. Der GitHub-Gesamtbestand ist separat in links.csv dokumentiert. Die unabhängige Abnahme des Registers steht aus.

[trials.csv](trials.csv) enthält 138 Zeilen, die drei unterschiedliche Ebenen abbilden.

- [#2365](https://github.com/Achi1984/meridian/pull/2365) enthält 85 M13-IDs. 39 mit negativem Quellwert. Ein lokaler Kandidat 7-flat-short. Die 27 zusätzlichen Wiederholungen verweisen mit duplicate_of auf die ursprünglichen IDs. Der M13-Registerhash entspricht dem Stand 61a32992d7721fa3434b85c7942636cfd39416da.
- [#2524](https://github.com/Achi1984/meridian/issues/2524) und #2525 decken M15.94 ab. Ein Haupttest, 15 Diagnosen. Alle 16 Zeilen sind mit der Originaltabelle m1594/results.csv feldweise abgeglichen. Der damalige Prüfstatus gilt nur für die publizierten Zusammenfassungen. Vier Zeilen waren nur inventarisiert. Spätere Nachweise sind separat zuzuordnen.
- [#2532](https://github.com/Achi1984/meridian/pull/2532) enthält zehn Regeln für BTC und ETH. Neun Ablehnungen und eine reine Forschungsidee. [#2537](https://github.com/Achi1984/meridian/pull/2537) dokumentiert null Freigaben.

Die Tabellen 1 bis 61 aus [#2528](https://github.com/Achi1984/meridian/pull/2528) erzeugen zusätzlich 1.952 Quellverweise mit Inhaltsfingerabdruck und zwei exakten Wiederholungen. Diese überlappen das Teilregister. Exakte Gleichheit meint gleiches Feld-Wert-Paar je Spalte. Semantische Übereinstimmung bleibt offen. Quellzeilen, Aliasse und GitHub-Belege ergeben keine Anzahl unabhängiger Versuche. Globale Holm- und DSR-Bewertung bleiben gesperrt.

## Quellen und Grenzen

In register_sources.sha256 liegen die Prüfsummen von 63 CSV-Dateien relativ zu scripts/. Für die ersten 62 gilt der Belegcommit a4514795556c46d5a099ffcf7d42b8da20b4a4df, für M17 gilt 70431e0c9dc2d442a33d11421023dfa6403e46aa. Die Commit-IDs bezeichnen archivierte Belege. Ein vollständiger Nachweis des damals ausgeführten Codes bleibt offen. source bezeichnet Tabelle und 1-basierten Datensatz ohne Kopf. issue_utc ist die Erstellung des Issues, kein Nachweis der unveränderten Vorabregistrierung. Leere Felder sind unbekannt. Die Spalte net_source_units enthält den publizierten net-Wert, bei M17 mean_net. Einheiten und Zeiträume unterscheiden sich. Keine Summen oder Rangfolge. Alle M13- und M15-Parameter, Benchmarks, Kostenmodelle und Rohdatenhashes sind noch nicht vollständig zugeordnet. Weitere Familien und unveröffentlichte Versuche bleiben offen.

## Lokale Reproduktion

Mit lokal vorhandenen Git-Objekten aus diesem Verzeichnis und dem Kontrollindex im vorherigen Auditordner arbeiten. Der lokale Vollindex records.csv enthält nur Quellverweise und Prüfsummen.

```sh
set -eu
src=$(mktemp -d)
out=$(mktemp -d)
while read -r sha name; do
  commit=a4514795556c46d5a099ffcf7d42b8da20b4a4df
  if [ "$name" = m17/research2531/trials.csv ]; then commit=70431e0c9dc2d442a33d11421023dfa6403e46aa; fi
  mkdir -p "$src/$(dirname "$name")"
  git show "$commit:scripts/$name" > "$src/$name"
done < register_sources.sha256
python3 register.py "$src" ../audit-controls-20261227/source_index.csv "$out"
diff -u trials.csv "$out/trials.csv"
echo "ba6d65d1494aa2c394adc90c5e8f97ad4c6116bad36afe597383cc45fc45951d  $out/records.csv" | sha256sum -c -
```
