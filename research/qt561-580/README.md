# QT561–580 · Wie viel trägt die BTC-Phase?

Vorab #3711 auf #3709, Kalender aus #3716. ALGO 120 bleibt ein Kandidat für die unveränderte Beobachtung. Die Abhängigkeit von drei Tagen und dem letzten Jahr ist zu groß für eine Freigabe. Der ALGO/DOT-Mix reduziert den beobachteten Rückgang, verdient bei doppelten Kosten mit Kelly aber nur deshalb 0,00 USDT, weil das Gewicht durchgehend null bleibt.

## QT561–565 · Verlustzerlegung im November 2022

ALGO vor Anwendung des zusätzlichen 200-Tage-Filters. 20 BTC20-positive Long-Termine vom 1. bis 8. November, 19 mit modellierter Ausführung. 1.000 USDT geplantes Nominal je Einstieg. Der zusätzliche Filter hätte alle ausgeschlossen. Summen in USDT bei einfachen Modellkosten.

|Zweig|Kurs|Einstieg|Ausstieg|Funding|Netto|
|---|---:|---:|---:|---:|---:|
|3 direkt|−83,18|−2,10|−2,04|−0,10|−87,43|
|17 passiv|−143,95|−3,04|−10,54|−0,32|−157,85|
|Gesamt|−227,14|−5,14|−12,58|−0,42|−245,27|

Am 7. und 8. November kosten die beiden größten Verluste zusammen 123,41 USDT. Selbst ohne Kosten und Funding bleibt der Monat deutlich negativ. legs.csv enthält die Einzelbeiträge für beide Kostenstufen. Rundungsdifferenzen möglich.

## QT566–570 · Filtertests

Januar bis November 2022–26, bekannte Historie. Unverändertes QT560-Modell mit 120 Minuten Haltedauer, direkt ab fünffachem Volumen, sonst anteilige passive Ausführung. 7 bp aktiv, 2 bp passiv, Funding separat. Teilmengen sind Schätzungen ohne Warteschlangenposition. Gleiches Signalangebot für alle Vergleiche. Basis BTC20 positiv, warm zusätzlich BTC-Tageseröffnung über SMA200, lag verschiebt nur den zweiten Filter um einen Tag.

ALGO mit warm erzielt bei 1.000 Nominal je Termin +462,72 gegenüber −98,53 in der Basis. 455,17 von 561,25 Verbesserung stammen allein aus 2022. Auch nach Weglassen jedes einzelnen Jahres bleibt die gefilterte Summe positiv. Ohne die drei besten UTC-Einstiegstage 10.10.2025, 28.09.2026 und 29.11.2024 fällt sie auf −128,63. Der Zeitversatz verändert nur vier ALGO-Signale. Der Vorteil gegenüber der Basis bleibt selbst ohne die drei Tage bestehen, die absolute Profitabilität nicht.

## QT571–575 · Konten ab 1.000 USDT

Durchlaufende Konten, Nettogewinn in USDT. Rückgang jeweils nur an Gruppenenden. Fix 25 % hat eine andere Risikoauslastung.

|warm|Kelly|Rückgang|Fix 25 %|Rückgang|Kelly bei doppelten Kosten|
|---|---:|---:|---:|---:|---:|
|ALGO|+35,84|3,31 %|+110,39|11,27 %|+11,82|
|Mix 50/50|+9,53|0,74 %|+28,71|9,51 %|0,00|

Kelly ohne 2026 ergibt −21,32 für ALGO. Ohne die drei besten Tage und mit neu berechneten Gewichten bleiben −0,86 bei nur einer aktiven Gruppe. Der Mix hat regulär 26 aktive Gruppen, alle 2026. Überlappungen werden gemeinsam gewichtet. Nur strikt zuvor abgeschlossene Gruppen mit Ausführung gehen in die Historie ein. Ab 30 Gruppen Viertel-Kelly mal n/(n+30), höchstens 1.000 USDT Kapitalbasis. Die Ausführungsanteile skalieren linear. Für jede Auslassung werden die folgenden Gewichte neu berechnet.

## QT576–580 · Nachvollziehbarkeit und Fortschreibung

stability.csv enthält Modellsummen, Differenz zur Basis, Wert ohne drei beste Tage und ohne das angegebene Jahr. capital.csv zeigt je Jahr die Änderung mit fortgeschriebener Historie. k und f sind Kelly und Fix, kdd und fdd maximale Rückgänge in Prozent. Jahr 0 bezeichnet den Gesamtzeitraum. stress.csv entfernt die drei besten Tage je Variante oder ein Jahr rückblickend. Das ist eine Diagnose, keine handelbare Regel.

Der getrennte Nachlauf 2026 reproduziert alle sechs gefilterten Kontopaare. Kein unabhängiger Vorwärtsnachweis. forward.py erwartet für 2027 einen vollständigen extern geprüften QT560-Export wie full.csv mit beiden Kostenstufen für abgeschlossene Signale, Zeitstempel UTC ohne Zone. Die Vollständigkeit des Signalkalenders und die Phasenberechnung müssen vor dem Import geprüft werden. Der Stichtag darf keine offene überlappende Gruppe teilen. Nur Januar bis November. Keine laufende Anbindung, keine neuen Marktergebnisse für 2027.

Claude #3712 bestätigt alle 40 Zerlegungen. Fünf lokale Tests, zwei identische Ergebnisläufe. Copilot #3714 kontrolliert den Kalender in #3716. Ab Branchwurzel mit Python 3.11+, pandas, numpy, Git und tar.

```sh
git fetch origin pull/3716/head
tmp=$(mktemp -d)
git archive d389df2837b58a13cb962b45bb04d46eae732f85 research/btc221-230 | tar -x -C "$tmp"
cp -R research/qt561-580 research/qt541-560 research/qt481-500 research/qt441-460 "$tmp/research/"
cd "$tmp/research/qt561-580"
python review.py
python stress.py
python -m unittest
# Optional mit geprüftem Export und passendem Stichtag
# python forward.py export.csv '2027-11-30 23:59:59'
```

Optionale Gegenprobe mit legs_ref.py aus Claude-Lauf 53193505209 im Python-Pfad über `python -c 'from review import read,november; from legs_ref import legs; print(len(november(read(),legs)))'`.
