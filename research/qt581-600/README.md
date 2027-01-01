# QT581–600 · Drei Gewinne und ein früher BTC-Ausstieg

Vorab #3727 auf #3718. Eingaben aus #3736. ALGO 120 im positiven BTC20-Regime über dem BTC-200-Tage-Mittel bleibt ein Forschungskandidat. Keine Änderung der Ausstiege. Ohne drei nachträglich identifizierte Einzeltrades fällt das ALGO-Kelly-Ergebnis von +35,84 auf −11,72 USDT.

## QT581–586 · Einzeltrades nach modelliertem Nettogewinn

Januar bis November 2022–26, UTC. Je 1.000 USDT geplantes Nominal. Auswahl nach QT560 bei einfachen Kosten. Einzeltrades und ganze UTC-Tage ergeben verschiedene Ranglisten.

| Einstieg UTC | Typ | Modell | Handelsdaten | Doppelte Kosten | Sekunden bis Zielmenge ein / aus |
|---|---|---:|---:|---:|---:|
|10.10.2025 22:31|Direkt|215,12|215,69|214,14|1,93 / 7,02|
|22.11.2024 23:31|Passiv|110,29|109,90|108,92|2,14 / 1,02|
|08.10.2026 08:01|Direkt|102,88|105,59|104,12|4,40 / 1,58|
|Summe| |428,29|431,18|427,18| |

fills.csv nutzt Binance USD-M aggTrades ab Sekunde 1 bis vor Sekunde 60. Direkte Käufe folgen anderen aggressiven Käufen bis zum Zielbetrag, direkte Verkäufe anderen aggressiven Verkäufen bis zur erworbenen Menge. Letzte Teilmenge anteilig, volumengewichteter Preis. Passiver Kauf am abgerundeten Limit 2 bp unter Eröffnung, sobald aggressive Verkäufe strikt darunter die gewünschte Stückzahl abdecken. Durchgehend 7 bp aktiv und 2 bp passiv je Seite, Funding separat. Die Zeitwerte laufen ab dem geplanten Ausführungszeitpunkt.

Diese Rechnung beansprucht die beobachtete Menge vollständig. Eigener Preiseinfluss, tatsächliche Warteschlange, genaue Geld-Brief-Spanne, Stückelung und garantierte Ausführung sind damit nicht geklärt. depth ist der zuletzt zuvor gemeldete Notionalwert auf der relevanten Seite bei 1 % Abstand, age das Alter in Sekunden. 17 bis 28 Sekunden alte Werte für 2024 und 2025 sind nur Kontext. Für 08.10.2026 fehlt bookDepth (HTTP 404). Alle fünf Handelsarchive und vier Tiefenarchive sind per Prüfsumme geprüft.

## QT587–592 · Früher verkaufen

changes.csv zeigt nur ausgeführte Fälle mit früherem Verkauf. effects.csv vergleicht den BTC-Rückgang aus #3736 mit 120 Minuten. year 0 ist die Summe. Die drei oben genannten Trades bleiben bei 120 Minuten. Unter dem zusätzlichen BTC-Filter verbessern sich bei ALGO 16 von 40 betroffenen Trades. Verbesserungen +405,78 und Verschlechterungen −397,32 ergeben +8,46 USDT. Ohne den besten Effekt vom 03.02.2025 bleiben −91,93. DOT verbessert sich in 12 von 33 Fällen um insgesamt +36,07, ohne besten Effekt −74,31. November 2022 vor dem Zusatzfilter verbessert sich bei vier Ausstiegen um +29,43. Im gefilterten Konto kommt kein November-2022-Trade vor.

## QT593–600 · Konten und Sensitivität

risk.csv. 1.000 USDT Start, über alle Jahre durchlaufend. Kontogewinne in USDT. Maximaler Rückgang nur an Gruppenenden. adaptive bezeichnet den bisherigen 120-Minuten-Ausstieg, shock den BTC-Ausstieg. Unveränderte QT580-Gruppen und Reservierung bis zum ursprünglichen Ende. Kein vorzeitiges Wiederanlegen. Viertel-Kelly ab 30 strikt abgeschlossenen gefüllten Gruppen mit Dämpfung n/(n+30). Mix 50/50 ohne Umverteilung.

| Konto | Kelly bisher | Kelly früher | Rückgang bisher / früher | Kelly doppelte Kosten bisher / früher |
|---|---:|---:|---:|---:|
|ALGO|35,84|31,80|3,31 / 4,40 %|11,82 / 9,99|
|Mix|9,53|19,29|0,74 / 1,01 %|0,00 / 0,00|

Der Mix bleibt bei doppelten Kosten ohne Einsatz. fixed verwendet rückblickend die Wurzel des Mittels der quadrierten Kelly-Quoten über gefüllte Gruppen. Das gleicht die Gewichtsskala an. Volatilität und tatsächlich eingesetztes Kapital können abweichen. Keine vorab handelbare Vergleichsquote. quarter nutzt fest 25 %. sensitivity.csv ersetzt nur die drei Gewinner durch die Nachrechnung (tape) oder entfernt sie vollständig (omit) und berechnet alle späteren Gewichte neu. Mit den Ersatzpreisen steigt ALGO auf +36,53. Bei Wegfall aller drei bleibt der Mix ohne Einsatz. Historische Diagnose ohne Vorwärtsnachweis.

Claude #3728 bestätigte die sechs Mengenberechnungen. Vier lokale Tests und sechs Referenztests. Alle Ergebnisdateien im zweiten Durchlauf identisch. Python 3.11+, pandas, numpy, Git, tar und curl. Erster Lauf lädt öffentliche Archive. Bei veränderter Archivabdeckung stoppt die Reproduktion.

```sh
git fetch origin pull/3736/head
tmp=$(mktemp -d)
git archive 72aec6fd6b225f73d2e4114bff78dbd5ae5c8268 research/btc171-180 research/btc231-240 | tar -x -C "$tmp"
cp -R research/qt581-600 research/qt561-580 research/qt541-560 research/qt481-500 research/qt441-460 "$tmp/research/"
cd "$tmp/research/qt581-600"
python audit600.py
python compare600.py
python sensitivity.py
python -m unittest
```

Optional mit tape_ref.py aus Claude-Lauf 53194978454 im Python-Pfad prüfen über `python -c 'from audit600 import run; from tape_ref import fill; print(run(fill))'`.
