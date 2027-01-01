# QT621–640 · DOT-Filter und gemeinsames Kapital

Vorab #3766 auf #3754. Eingaben aus #3771. Kein Einsatz. Das Auslassen der Fehlausbrüche verbessert DOT isoliert, macht das gemeinsame Kelly-Konto aber stärker von gleichzeitigen Verlusten abhängig. Positive relative Stärke als alleinige Zusatzbedingung verschlechtert alle fünf Einzelrechnungen.

## QT621–625 · DOT bei 1.000 USDT Nominal je Einstieg

|Januar bis November|Basis|Ohne Fehlausbruch|Ohne Fehlausbruch bei doppelten Kosten|
|---|---:|---:|---:|
|2023|−71,12|18,71|−2,42|
|2024|−148,23|21,67|−16,48|
|2025|−44,79|53,43|32,48|
|2026|65,45|4,98|−7,65|
|Gesamt|−198,69|98,79|5,93|

2022 kein Termin nach BTC-Filter. Bei einfachen Kosten bleiben alle vier Jahre positiv. 2026 kostet das Auslassen 60,47. Ohne die drei besten UTC-Einstiegstage verbleiben −210,98. Von 227 Terminen mit 178 Füllungen bleiben 113 mit 91 Füllungen. Ein Fehlausbruch bedeutet Hoch über den letzten 20 abgeschlossenen 15-Minuten-Kerzen und Rückkehr bis zum vorherigen Hoch oder darunter bei Schluss. ALGO bleibt in dieser Variante unverändert.

## QT626–630 · Relative Stärke

Separater Versuch auf gleichem Kalender, nur bei positiver beta-bereinigter Stundenrendite. ALGO fällt von +462,72 auf −57,71 und DOT von −198,69 auf −237,23. ADA, XLM und XRP erreichen −56,50, −42,80 und −44,30, jeweils nur 2026. Keine Kombination mit dem DOT-Filter. Ausstiege nach 120 Minuten. Ausführung unverändert aus QT620 mit modellierten Teilfüllungen, Funding, 7 bp aktiv und 2 bp passiv je Seite. Doppelte Kosten lassen Funding unverändert. Historische Überschneidungen und kleine Stichproben begrenzen die Aussage.

Bei ALGO lag der Median des relativen Volumens bei Gewinnern bei 3,22 gegenüber 2,76 bei übrigen Füllungen. Der Anteil aggressiver Käufer betrug im Median 46,32 % gegenüber 45,15 %. Bei DOT war der Volumenunterschied umgekehrt. Keine Schwelle abgeleitet.

## QT631–638 · Portfolio ALGO/DOT

Durchlaufende Konten ab 1.000 USDT. Gleiche Aufteilung ohne Umverteilung, gemeinsame Reservierungen und geschrumpftes Viertel-Kelly wie QT580. Keine Gewichte aus zeitgleichen Ausstiegen. Jahreszeilen zeigen Beiträge zum Kontogewinn. Rückgänge nur an Gruppenenden.

|Variante|Kelly netto|Rückgang|Fix 25 %|Vorjahresquote|Kelly bei doppelten Kosten|
|---|---:|---:|---:|---:|---:|
|Basis|9,53|0,74 %|28,71|0,00|0,00|
|Nur DOT gefiltert|4,43|3,46 %|67,52|27,11|5,32|
|Relative Stärke|0,00|0,00 %|−39,78|0,00|0,00|

Die Vorjahresquote ist ab 2024 je Jahr die Wurzel des Mittels der quadrierten Kelly-Quoten aller gefüllten Vorjahresgruppen einschließlich Nullgewichten. 2023 bleibt sie null. Die Vergleichskonten haben verschiedene Risikoverläufe. Bei gefiltertem DOT betrug die Vorjahresquote 5,49 %, 4,89 % und 12,94 %. Unter doppelten Kosten bleiben +0,28 USDT. Das Kelly-Modell setzt dann in nur 26 statt 88 Gruppen Kapital ein. Der höhere Kelly-Gewinn trotz höherer Kosten folgt aus dem veränderten Einsatz.

Am 03.02.2025 um 00:16 UTC bestehen beide Signale beide Filter. Bei gefiltertem DOT setzt Kelly 21,90 % ein und verliert 34,59 USDT. Die Basis setzt null ein. Ohne diesen schlechtesten gemeinsamen Einstieg und mit neu berechneter Historie steigt Kelly auf 79,66 bzw. 46,00 in der Basis. Ohne die drei besten Tage der jeweiligen Variante fällt Kelly mit DOT-Filter auf −3,08. Die Auslassungen sind nachträgliche Diagnosen.

## QT639–640 · Prüfung und Reproduktion

single.csv enthält Einzelmärkte, ex3 ohne die drei besten Tage und exyear ohne das angegebene Jahr. accounts.csv enthält Basis, Auslassungen und Quote. Jahr 0 bezeichnet den gesamten Zeitraum. joint.csv ordnet zeitgleiche Füllungen der jeweiligen Kelly-Gruppe zu. profile.csv vergleicht die Mediane. Claude #3767 prüfte 54 Vorjahresquoten. Copilot #3769 kontrollierte die 581 Residuen in #3771. Drei lokale Tests und vier reproduzierte CSV-Dateien.

Python 3.11+, pandas, numpy, Git und tar. Ab Branchwurzel ausführen.

```sh
git fetch origin pull/3771/head
tmp=$(mktemp -d)
git archive e5902caf626e89cbb241adc21e1cf06a69776b47 research/btc251-260 | tar -x -C "$tmp"
cp -R research/qt621-640 research/qt601-620 research/qt561-580 research/qt481-500 research/qt441-460 "$tmp/research/"
cd "$tmp/research/qt621-640"
python compare640.py
python joint.py
python -m unittest
```

Optional mit rms_ref.py aus Claude-Lauf 53198027209 im Python-Pfad prüfen über `python -c 'from compare640 import analyze; from rms_ref import rms; analyze(rms)'`.
