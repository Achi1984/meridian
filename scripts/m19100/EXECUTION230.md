# M19.226–230 · Was die archivierten ALGO-Bücher belegen

**Kein historischer Einstieg lässt sich mit einem zeitgleichen Buchstand prüfen.** Für OKX ALGO-USDT-SWAP liegen 24 verschiedene Buchstände vom 26.12.2026 zwischen 17:24:46,805 und 17:29:10,555 UTC vor. Die 123 eingefrorenen Signale enden bereits am 20.12.2026. Zu keinem Signal und zu keinem geplanten Einstieg fünf Minuten später liegt ein Buch am jeweiligen Zeitpunkt oder innerhalb der folgenden 60 Sekunden vor. Die 123 Zeitpunkte sind Signalkandidaten, keine bestätigten Orders.

## Sichtbare Preise und Mengen

[Messwerte](execution230.csv) aus [24 kompakten Buchständen](books230.csv). Der Spread ist die Differenz aus bestem Brief und bestem Geld geteilt durch deren Mittelwert. Das angezeigte Nominal je Seite ist die Summe aus Preis mal Kontraktzahl mal 10 ALGO über die jeweilige Zahl der Stufen.

| Beobachtung | Minimum | Median | Maximum |
|---|---:|---:|---:|
| Spread in Basispunkten | 0,923 | 0,924 | 2,772 |
| Bestes Geld, USDT | 1,08 | 44,38 | 484,41 |
| Bester Brief, USDT | 2,17 | 55,23 | 768,79 |
| 20 Geldstufen, USDT | 5.356,07 | 16.549,68 | 18.691,43 |
| 20 Briefstufen, USDT | 10.110,28 | 21.532,86 | 24.277,78 |
| Abstand zwischen Buchständen, Sekunden | 8,70 | 9,95 | 29,30 |

Für 1.000 USDT reichte die Anzeige am besten Kurs auf keiner Seite. Über alle 20 Stufen zeigte jedes Buch beidseitig mindestens 1.000 USDT. Ob diese Mengen bei Orderankunft verfügbar gewesen wären, ist unbekannt. Die Stichprobe umfasst nur 263,75 Sekunden. Sie trägt keine Aussage über typische Bedingungen in anderen Zeitfenstern, Märkten oder über die Höhe eines Kostenaufschlags.

## Messlücken

Die betrachteten Archive enthalten Börsenzeitpunkte der Buchstände, jedoch keine zuordenbaren lokalen Empfangszeiten, Orderversandzeiten, Bestätigungen oder tatsächlichen Ausführungen. Der Abstand von zwei Buchständen misst ausschließlich die Abtastung. Auch die fünfminütige Wartezeit ist eine Strategievorgabe. Die Zeilen mit `n=0` kennzeichnen nicht beobachtbare Messgrößen. Weder die Fillquote noch die Latenz, die realisierte Slippage oder die ausführbare Tiefe werden mit null angesetzt. Die frühere statische Buchrechnung und Kerzenumsätze werden nicht als Fills gewertet.

Für eine spätere Prüfung wären verknüpfbare Order- und Ausführungskennungen, synchronisierte Börsen- und Empfangszeiten, Sende- und Bestätigungszeiten, Buchstände samt Sequenz vor und bei Orderankunft sowie Teilmengen, Preise, Gebühren, Ablehnungen und Stornierungen erforderlich. Die Prüfung hat keine Erfassung gestartet.

## Reproduktion

`python execution230.py` und `python -m unittest test_execution230` verwenden die numerische Datei mit sieben Feldern je Buchstand und ausschließlich die Spalte `signal` aus [activity170.csv](activity170.csv). Der Code prüft die gemeinsame Prüfsumme. Die Zeilen `indicator` zählen Treffer in `total`, die übrigen Spalten beschreiben die Einzelmessungen.

Optional gleicht `python execution230.py /tmp` die Daten vor der Auswertung mit `m194/book`, `m194/depth/*.json` einschließlich Kontraktspezifikation und `m195relative/replay/signals.csv` ab. Der Vergleich prüft Instrument, Preisreihenfolge, Kontraktzahlen, Zeitstempel und die berechneten Summen. Alle Auswertungen laufen offline.
