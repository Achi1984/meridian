# QT521–540 · Wann sofort kaufen?

Festlegung #3687, Daten aus #3696. Forschungsstand ohne Anbindung an Orders oder Konten. Der Wechsel hilft ALGO 2024–26, bei DOT und XRP schneidet passiv besser ab. Die frühere Gegenprobe in BTC210 warnt vor einer Fortschreibung des Vorteils. Keine Aktivierung.

## Ausführung

QT521–525 prüfen 108 Archive mit veröffentlichten Prüfsummen, 362 Termine in positivem BTC-Regime und beide Kostenstufen. ALGO-Teilmengen aus QT500, DOT und XRP neu anhand aggregierter Verkäufe. Kauf eine Minute nach geplantem Termin. Preislimit 2 bp darunter, Tickannahmen DOT 0,001 und XRP 0,0001. Aggregierte aggressive Verkäufe strikt darunter ab Sekunde 1 bis vor Sekunde 60, geteilt durch geplante 1.000 USDT, begrenzt auf 100 %. Tatsächliche Warteschlange und Spread fehlen. Aktiver Verkauf nach 120 Minuten. Modellkosten 7 bp aktiv und 2 bp passiv pro Seite, zusätzlich verdoppelt, mit Funding. Nicht ausgeführte Anteile bleiben ungenutzt.

QT526–530 wählen vorab direkt bei mindestens fünffachem Basisvolumen in der letzten abgeschlossenen Viertelstunde gegenüber dem Median der vorherigen 96. Sonst passiv mit Teilmenge. Summen in USDT je 1.000 geplantes Nominal je Einstieg ohne Wiederanlage. Januar bis November.

| Markt | Direkt | Teilfüllung | Wechsel | Wechsel doppelte Kosten |
|---|---:|---:|---:|---:|
|ALGO 2024|23,76|156,14|215,01|109,64|
|ALGO 2025|−230,49|82,88|97,18|29,63|
|ALGO 2026|176,71|173,53|180,73|129,48|
|DOT 2026|−21,97|95,78|80,34|41,85|
|XRP 2026|−7,09|−20,21|−28,23|−57,14|

Alle fünf Wechsel-Ergebnisse werden ohne die drei größten Beiträge pro Zeile negativ. Die 95 ALGO-Direkteinstiege ausschließlich ab fünffachem Volumen über die fünf Fenster 2022–26 summieren sich auf +371,03 bzw. +237,67 bei doppelten Kosten. Für 2022–23 fehlen in dieser Arbeit Teilmengen. Der Wechsel wurde daher nur für 2024–26 getestet. Die vorangehenden Jahre allein ergeben im direkten Volumenarm −172,93. Daten aus früheren Untersuchungen und mehrere abhängige Vergleiche.

QT531–535 verknüpfen die OI-Zunahme aus QT520 (20 bis 5 Minuten vor Signal) mit mehr als 50 % aggressiven Käufen am gesamten Basisvolumen der 15 abgeschlossenen Minuten. Nur 23 Termine erfüllen beides, davon 19 bei ALGO. Wechsel zusammen +18,45 bzw. −2,21 unter Stress. Die Gruppe überlappt den Volumenarm und dient der Diagnose. Keine Filterfreigabe. routes.csv enthält die Einzelwerte, summary.csv die Gruppen. ex3 entfernt bis zu drei größte positive Beiträge.

QT536–540 nutzen 157 Termine 2026 und das QT500-Gruppenmodell. Maximal ein Drittel des gemeinsamen Budgets pro Markt. Ungefüllte Limits binden eine Minute, sonst 120. Ab 30 strikt abgeschlossenen Gruppen mit Ausführungen Viertel-Kelly mal n/(n+30), Kapitalbasis höchstens 1.000 USDT. Das Modell skaliert die bei 1.000 USDT abgeleiteten Teilquoten linear. Keine neue Schätzung der Ausführbarkeit für kleinere Orders. Rückgänge nur an Gruppenenden. 1.000 Start, Wechsel endet bei 1.010,71 und mit doppelten Kosten bei 1.000,88. Im Stress ist die rein passive Rechnung mit 1.002,90 besser. Direkte Ausführung hat dort null gewichtete Gruppen. trace.csv und accounts.csv enthalten die Verläufe und die Vergleichsrechnung mit 25 %. Claude #3688 bestätigte die Wahl und Teilrechnung in 724 Fällen, Copilot #3690 die Kaufanteile für 362 Termine.

## Reproduktion ab Branchwurzel

Python 3.11+, pandas, Git, tar und curl. Erster Lauf lädt öffentliche Archive. Keine Zugangsdaten.

```sh
git fetch origin pull/3696/head
tmp=$(mktemp -d)
git archive a7b2c864bb553b0ef10afb66c6ac0848715bcd3b research/btc171-180 research/btc191-200 research/btc201-210 | tar -x -C "$tmp"
cp -R research/qt521-540 research/qt501-520 research/qt481-500 research/qt461-480 research/qt441-460 research/qt161-180 "$tmp/research/"
cd "$tmp/research/qt521-540"
python route540.py
python -m unittest
```

Optional mit route_ref.py aus Claude-Lauf 53189880814 und buy_ref.py aus #3690 im Python-Pfad prüfen über `python -c 'from route540 import run; from route_ref import route; from buy_ref import buy_share; run(route,buy_share)'`.
