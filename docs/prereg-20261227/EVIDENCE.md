# Abgleich der 1.952 publizierten Ergebniszeilen

[evidence.csv](evidence.csv) erweitert den bisherigen Index records.csv um die tatsächlichen Quellwerte und die Einordnung der Zeilen. Alle 1.952 Feldfingerabdrücke stimmen in der ursprünglichen Reihenfolge überein. Jede Zeile bleibt für Freigaben gesperrt. Es wurde kein Test wiederholt.

[evidence_sources.csv](evidence_sources.csv) verknüpft 61 Tabellen mit 56 Issues. 67 der 68 Kombinationen aus Tabelle und Issue sind im jeweiligen README des archivierten Commits als Issue-Nummer erkennbar. Für m1490/results.csv ist [#2456](https://github.com/Achi1984/meridian/issues/2456) anhand des inhaltlichen Umfangs M14.86–90 zugeordnet, deshalb plan_scope. Die Issue-Erstellung belegt weder die Unveränderlichkeit der Planung noch die vollständige Vorabfestlegung. Der Quellcommit belegt die Publikation, der tatsächlich ausgeführte Code kann abweichen.

| Feld der Originaltabelle | Zeilen | Negativ | Positiv | Keine Einstufung |
|---|---:|---:|---:|---:|
| net | 1.913 | 633 | 1.280 | 0 |
| account_pct | 28 | 12 | 16 | 0 |
| Kein passendes Feld | 11 | 0 | 0 | 11 |

Die 11 offenen Werte betreffen acht Rotationsdiagnosen und drei qualitative Entscheidungen. Die Tabelle enthält unterschiedliche Konten, Zeiträume, Kontrollfälle und Kostenszenarien. Eine Addition von Erträgen, eine Trefferquote oder die Zahl unabhängiger Versuche lassen sich daraus nicht ableiten. Die Zeilen überlappen das ältere Detailregister. alias_of verweist bei 27 wiederholten M13-IDs auf eine ursprüngliche ID. exact_copy_of verweist in zwei Fällen auf eine andere Zeile mit feldweise identischem Inhalt. Semantische Doppelungen bleiben zusätzlich möglich.

## Leseschlüssel

- source nennt die Tabelle und den einbasierten Datensatz ohne Kopfzeile. Das Paar aus Pfad vor dem # und issue verbindet beide Tabellen.
- rule und context übernehmen Variantenmerkmale der Quelle. n und trades bleiben getrennt. bp stammt aus bp bzw. bps. Die genaue Kostenkonvention ist im verlinkten Original zu prüfen.
- USDT_plan bezeichnet die im jeweiligen Studienumfeld dokumentierte Rechnungseinheit, keine unabhängige Überprüfung aller Einzelbuchungen. pct stammt aus account_pct. Leere Felder oder unknown sind ungeklärt.
- double, stress und source_flags geben nur vorhandene Felder wörtlich wieder. Es gibt keine nachträgliche Ergänzung fehlender Kosten oder Freigaben.
- Weiter offen bleiben die unabhängige Zuordnung aller Parameter, Rohdatenstände, Benchmarks und die Trennung von Hypothesen und Teilrechnungen. Der Umfang dieser Bestandsaufnahme ist auf die 61 Tabellen beschränkt.

## Reproduktion

Den Quellordner scripts des Git-Commits a4514795556c46d5a099ffcf7d42b8da20b4a4df als SCRIPT_DIR bereitstellen. Aufruf im Ordner dieses Dokuments.

```sh
set -eu
dest=$(mktemp -d)
python3 evidence.py "$SCRIPT_DIR" ../verification-20261227 ../audit-controls-20261227/source_index.csv "$dest"
diff -u evidence.csv "$dest/evidence.csv"
diff -u evidence_sources.csv "$dest/evidence_sources.csv"
python3 -m unittest -q evidence_test
```
