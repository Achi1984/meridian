# WT181–210 · SOL nach Kaskaden mit positivem BTC-Verlauf

**Keine Freigabe.** Die Ausstiegsreihenfolge ist für die 107 bekannten Positionen bestätigt. Die historische Rendite hängt stark von 2025 ab. Für 1.736 der 1.795 Kalendertage fehlt ein direkter Liquidationsdatensatz. Die Regel und alle Ergebnisse aus [WT180](../wt180/README.md) bleiben unverändert.

[Vorabplan](PLAN.md) · [Tagesabdeckung](coverage.csv) · [Ausstiege](fills.csv) · [Jahresvergleich](years.csv)

## WT181–188 · Welche Historie ist verfügbar?

Januar 2022 bis November 2026, SOLUSDT USD-M, UTC. Alle 59 zugänglichen Monatsersten wurden erneut geladen und auf Symbol, Datum, Handelsseite, Wert sowie Empfang im selben Viertelstundenbalken geprüft. 41.379 berücksichtigte Meldungen ergeben 1.948 Kaskadenbalken. Die monatlichen Anzahlen stimmen mit WT180 überein. Das sind 3,29 % der Kalendertage. Die übrigen Tage sind in der Tabelle als unbeobachtet mit leeren Ereignisfeldern erfasst. Auch ein beobachteter Tag kann Lücken haben.

Beide Binance-Archivabfragen für SOLUSDT unter daily und monthly liquidationSnapshot ergaben leere, nicht abgeschnittene Listen. [Tardis](https://docs.tardis.dev/downloadable-csv-files/overview) liefert ohne Schlüssel Monatserste. Laut [Beschreibung des Binance-Feeds](https://docs.tardis.dev/historical-data-details/binance-futures) wird seit April 2021 nur die letzte Zwangsorder je Symbol im 1.000-ms-Fenster gemeldet. Auch eine längere Aufzeichnung dieses Feeds würde einzelne Ereignisse innerhalb einer Sekunde verlieren. OHLC-Kurse, Open Interest und Heatmaps ersetzen keine Meldungen. Für einen durchgehenden Test fehlen archivierte Meldungen mit Ereignis- und Empfangszeit sowie die dazugehörige lückenlose Eingabereihe.

## WT189–198 · Wie gut lassen sich die Ausstiege belegen?

Die 107 WT180-Positionen wurden über den SHA-256-geprüften SOL-Datensatz erneut ausgewählt. Die 58 täglichen Binance-Transaktionsarchive wurden gegen ihre veröffentlichten Prüfsummen abgeglichen. In den Ausstiegskerzen liegen 4.479.646 Einzeltransaktionen. Der jeweils erste Kontakt mit Stop oder Ziel innerhalb dieser Kerze stimmt in allen 107 Fällen mit WT180 überein. Damit ist die Reihenfolge innerhalb der gewählten Kerze überprüft. Frühere Kerzen und Einstiege stammen weiterhin aus dem eingefrorenen Modell.

| Ereignis | Anzahl | Erster Umsatz ab +1 s mehr als 7 bp ungünstiger | Frischer Buchkurs | Menge am besten Kurs ausreichend |
|---|---:|---:|---:|---:|
| Stop | 55 | 5 | 41 | 41 |
| Ziel | 52 | 7 | 34 | 32 |
| Gesamt | 107 | 12 | 75 | 73 |

Der erste Umsatz ab einer Sekunde nach Kontakt liegt im Median 1.020 ms danach. Der gerichtete Preisnachteil gegenüber dem Modell beträgt im Median 0,02 bp, maximal 29,22 bp am 01.10.2023. Drei Fälle überschreiten 14 bp und einer 21 bp. Bei den 75 verfügbaren Geld- oder Briefkursen überschreiten 13 Fälle 7 bp. Kursabstände sind vor Gebühren gemessen. 7 bp je Seite im Modell umfassen bereits die modellierten Ausführungskosten. Diese Beobachtungen werden weder hinzuaddiert noch als eigene Ausführung gebucht. Insbesondere kann ein bereits liegendes Gewinnlimit anders ausgeführt werden.

Für die Buchprüfung müssen Börsen- und Empfangszeit zum Prüfzeitpunkt jeweils höchstens eine Sekunde alt sein. Die Zusatzprüfung der vier offenen Fälle am Monatsersten mit fünf Preisstufen zeigt am 01.02. und 01.11.2023 jeweils genügend Menge auf den ersten beiden Stufen zusammen. Zwei Zeitpunkte bleiben ohne frischen Stand. 30 weitere Ausstiege liegen außerhalb der Monatsersten. Somit ist für 75 von 107 Positionen die sichtbare Menge plausibel. Warteschlange, Latenz und eigene Füllung bleiben unbekannt.

## WT199–205 · Beitrag von 2025

Start 150 USDT je Rechnung, zwei Drittel Nominal, Wiederanlage und historische Finanzierung wie WT180. Die Spalten zeigen den Endwert bei 7, 14 und 21 Basispunkten je Seite. Ausschlüsse verwenden das UTC-Einstiegsjahr und belassen alle übrigen Positionen in ihrer bisherigen Folge.

| BTC-Bedingung | Zeitraum | Trades | 7 bp | 14 bp | 21 bp |
|---|---|---:|---:|---:|---:|
| Ja | Alle Stichprobentage | 107 | 184,25 | 166,75 | 150,89 |
| Ja | Ohne 2025 | 86 | 160,00 | 147,64 | 136,23 |
| Nein | Alle Stichprobentage | 234 | 182,13 | 146,40 | 117,66 |
| Nein | Ohne 2025 | 193 | 151,01 | 126,09 | 105,27 |

Mit BTC-Bedingung stieg das Modellkonto 2025 von 147,15 auf 169,47 USDT. Das sind 22,31 USDT oder 65,1 % des gesamten Gewinns. Beim Weglassen des Jahres entfallen inklusive späterer Wiederanlage 70,8 % des Gewinns. Nur der Ausschluss von 2025 führt bei doppelten Kosten mit BTC-Bedingung unter 150. Ohne 2025 und zusätzlich ohne die drei besten verbleibenden Einstiegstage bleiben bei einfachen Kosten 145,96 USDT. Das sind Konzentrationsprüfungen auf bereits bekannter Historie. Kein neuer unabhängiger Renditenachweis.

## WT206–210 · Gegenrechnung

[Copilot #3827](https://github.com/Achi1984/meridian/blob/b2080901e5c0b763e160243c35bf3a3379083783/research/wt210-copilot/year_ref.py) bestätigt für alle zehn Jahresauslassungen Endwerte bei einfachen und doppelten Kosten sowie den Rückgang zwischen Abschlüssen. [Claude #3825](https://github.com/Achi1984/meridian/actions/runs/53201973082) lieferte die [Kontaktreferenz](references/contact_ref.py) aus dem Workflow-Artefakt 18426138644, Git-Blob 965df05cd4954c79a3cf43a5ddfdc60aa51e0cdf. Sie bestätigt auf 107 reduzierten historischen Sequenzen den ersten Kontakt und die Folgetransaktion sowie 6.250 synthetische Grenzfälle. Die Gegenrechnungen prüfen die Implementierung anhand gleicher Eingaben.

Sieben lokale Tests bestanden. Keine Aktivierung. Der temporäre Abrufworkflow wurde nach der Prüfung entfernt.

### Nachrechnen

Im Verzeichnis research/wt210 mit Python 3.12 zuerst `sha256sum -c SHA256SUMS`, dann `python check210.py` und `python -m unittest discover`. Die beiden mitgelieferten Referenzmodule mit `PYTHONPATH=references python audit210.py` prüfen. Die Prüfung verwendet nur die dokumentierten, reduzierten Sequenzen mit den Extremwerten vor dem Kontakt, dem ersten Kontakt und den Transaktionen unmittelbar vor und ab der Zeitgrenze. In fills.csv sind Zeitstempel in UTC-Millisekunden und Mengen in SOL angegeben. Ein positiver Abstand bedeutet einen ungünstigeren Preis.

Die sechs JSON-Dateien wurden nach dem Export gegen die SHA-256-Werte der [Transaktionsprüfung](https://github.com/Achi1984/meridian/actions/runs/53202117069), der [Quellenprüfung](https://github.com/Achi1984/meridian/actions/runs/53202278859) und der [Tiefenprüfung](https://github.com/Achi1984/meridian/actions/runs/53202404216) geprüft. Für eine neue Erhebung in einer separaten Kopie `python inventory.py`, danach `python tape210.py 0` bis `python tape210.py 3` und schließlich `python depth210.py` ausführen. Die Umbenennung von exits.py zu tape210.py vermeidet einen Namenskonflikt beim Import. Die Datenquellen können ihre Archive revidieren.
