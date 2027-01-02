# TTF271–300 | Trendstärke und Schutzregeln

[Vorabplan #3931](https://github.com/Achi1984/meridian/issues/3931) auf #3910. Alle 18 Läufe nutzen bekannte Entwicklungsdaten 2022–2026. Keine neue Variante zur Aktivierung empfohlen. TTF135 bleibt Vergleichsmaßstab.

## Methoden

- TTF271–275 teilt die BTC-Nettoänderung über 14 Tage durch die Summe der absoluten täglichen Kursänderungen. Bei Stillstand null. Das Vorzeichen zeigt allein die Richtung. Der Betrag misst, wie geradlinig der Kurs verlief. Keine Optimierung der Fenster.
- TTF276–280 erfasst positive Effizienz unter dem Wert vor sieben Tagen. 327 von 1826 Tagen.
- TTF281–285 erfasst steigenden BTC-Schluss über sieben Tage bei niedrigerer Summe des BTC-Basisvolumens gegenüber den vorherigen sieben Tagen. 474 Tage. Beide Warnungen gleichzeitig an 99 Tagen, einschließlich nicht investierter Tage.
- TTF286–290 halbiert Dienstag bis Sonntag bei beiden Warnungen und BTC-Schluss über dem UTC-Montags-Open. Gewertet wird die BTC-Bewegung seit Montag. Ein Gewinn des gesamten Depots ist damit nicht sichergestellt.
- TTF291–295 testet separat eine Halbierung bei BTC und gehaltenem Altcoin jeweils unter ihrem Montags-Open. Beide Varianten behalten TTF40 bei und erlauben höchstens eine gemeinsame Halbierung je Woche. Der Montag setzt die Signale zurück.
- TTF296–300 repliziert die TTF135-Basis für beide Körbe, testet mit verdreifachten Kosten und verschiebt alle Ausführungen um 24 Stunden bei identischen Signalstichtagen. FORWARD.md und rules.py bereiten ausschließlich eine spätere Beobachtung vor.

## Ergebnisse

Je 1000 USDT Spot ohne Hebel. Ursprünglicher Korb ETH, SOL, XRP, ADA, BNB. Zweiter Korb LTC, LINK, DOT, ATOM, BCH. Gemeinsamer BTC-Anteil. Handel zum folgenden UTC-Open, Kostenmodell inklusive Reibung, letzter Verkauf zum Endschluss. Historische Opens sind keine nachgewiesenen Fills. Rückgang nach Tagesschluss. Erste zwei Kennzahlen bei 7 Basispunkten pro Seite.

| Korb und Regel | Ende USDT | Rückgang | 21 bp | 21 bp + 24 h |
|---|---:|---:|---:|---:|
| Original TTF135 | 3155,56 | −26,39 % | 2879,62 | 2661,94 |
| Original TTF290 | 2759,37 | −26,00 % | 2499,81 | 2184,44 |
| Original TTF295 | 2257,28 | −24,27 % | 2017,42 | 2219,31 |
| Transfer TTF135 | 1612,47 | −22,82 % | 1484,27 | 1470,02 |
| Transfer TTF290 | 1407,62 | −25,59 % | 1286,13 | 1281,50 |
| Transfer TTF295 | 1525,94 | −22,17 % | 1379,82 | 1225,68 |

TTF290 veränderte im Original 19 Wochen, davon zwei frühere Kürzungen und 17 zusätzliche. Zwölf bessere und sieben schlechtere Wochen. Die Woche ab 06.11.2023 allein kostete 10,08 Prozentpunkte Wochenrendite. In den geänderten Wochen summierten sich vermiedene Verlustanteile auf 6,24 und entgangene Gewinnanteile auf 27,65 Prozentpunkte. Für TTF295 waren es 20,52 und 46,05 Punkte bei 49 Änderungen. Die Summen sind auf die ursprünglichen Verluste bzw. Gewinne begrenzt, ohne Wiederanlage und ohne mögliche Kostenfolgen in anderen Wochen. Endstände berücksichtigen alle Kosten und Wiederanlage.

Aktive TTF135-Wochen mit positiver BTC-Effizienz erzielten im Original durchschnittlich +1,18 % gegenüber +0,68 % für die übrigen. Im zweiten Korb +0,25 % gegenüber +0,82 %. Damit überträgt sich der Richtungsunterschied nicht. Keine Regel erreicht die Drawdown-Zielmarke von 20 %.

## Wiederholung und Prüfung

Im Verzeichnis research/ttf300 mit Python 3.11+ laufen `python -m unittest` und `python verify300.py` ohne Kursdateien. Für die Vollrechnung elf Cubrik-CSV gemäß ../ttf180 in data/ bereitstellen. `python run300.py` und `python verify300.py --rolling` prüfen Hashes, sechs Basiskontrollen und den ursprünglichen Korb zu 1824 aufeinanderfolgenden Stichtagen ab 03.01.2022. Die beiden Tage vor diesem ersten Montag sind ohne Position. weekly.csv enthält sechs Reihen zu je 261 Wochen einschließlich Endteilwoche. daily.csv enthält die sechs täglichen Basiskostenkurven. results.json dokumentiert alle Kostenvarianten, Jahreswerte und Konzentration.

Unabhängige Bisektion bestätigt beide Originalvarianten bei 7 und 21 bp. Copilot #3934 bestätigt alle 1826 Volumenvergleiche. Claude-Auftrag #3932 separat.
