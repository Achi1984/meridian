# WT151–180 · SOL-Kaskaden mit positivem BTC-Verlauf

**Keine Freigabe.** Die Verbesserung im bekannten Zeitraum beträgt 2,13 USDT gegenüber dem ungefilterten Pfad. Beide zusätzlichen SOL-Stichproben verlieren. Unter doppelten Kosten bleibt keiner der vier Vergleichsmärkte über dem Startwert. Die Regel bleibt unverändert dokumentiert. Kein Eingriff in iOS, Paperbots oder M19.183.

[Vorabplan](PLAN.md) · [Ergebnistabelle](results.csv) · [GitHub-Lauf](https://github.com/Achi1984/meridian/actions/runs/53201164326) · [WT150](../wt150/README.md)

## WT151–155 · Die Reihenfolge entscheidet

Januar 2022 bis November 2026, 59 Monatserste mit direkten Liquidationsmeldungen. Alle Kontowerte in USDT bei 150 Startwert je Rechnung. 7, 14 oder 21 Basispunkte je Seite inklusive modellierter Ausführungskosten, dazu historische Finanzierung. Die Spalte Rückgang misst den größten Verlust ab einem Hoch zwischen abgeschlossenen Positionen.

| SOL | Trades | Gewinne | 7 bp | 14 bp | 21 bp | Rückgang |
|---|---:|---:|---:|---:|---:|---:|
| Ungefiltert | 234 | 104 | 182,13 | 146,40 | 117,66 | 11,08 % |
| Nachträglich BTC-positiv ausgewählt | 93 | 44 | 173,88 | 159,43 | 146,16 | 7,49 % |
| BTC vor Belegung geprüft | 107 | 52 | 184,25 | 166,75 | 150,89 | 10,08 % |

Alle 93 früheren BTC-positiven Einstiege bleiben erhalten. Die frei gewordene Zeit erlaubt 14 weitere mit acht Gewinnen. Die Hauptrechnung umfasst nur 43 UTC-Einstiegstage. Der BTC-Filter entstand aus der Betrachtung dieser Historie in WT150. Der Vergleich ist explorativ.

WT120 bleibt die Grundlage. Innerhalb einer Viertelstunde müssen mindestens drei verschiedene Meldesekunden derselben Richtung in weniger als 60 Sekunden liegen. Kaskaden in beiden Richtungen im selben Balken entfallen. Open Interest muss zwischen den beiden Balkenanfängen sinken. Der in Kaskadenrichtung gemessene Anteil aggressiver Nettokäufe bzw. Nettoverkäufe ist zunächst positiv und im Folgebalken niedriger. Einstieg in Kaskadenrichtung zur nächsten Eröffnung, wenn der zuletzt abgeschlossene BTC-Schlusskurs strikt über dem Schlusskurs 96 Viertelstunden zuvor liegt. Diese Bedingung gilt auch für Shorts. Eine Position je Markt bis einschließlich Ausstiegskerze. Nominal zwei Drittel des jeweils aktuellen Kapitals, Stop 1,5 %, Ziel 2,5 %, bei unklarer Reihenfolge innerhalb der Kerze zuerst der Stop. Keine Parameterwahl nach Ergebnis.

## WT156–165 · Zusätzliche Zeiträume und andere Märkte

| Separate Rechnung | Trades | Gewinne | 7 bp | 14 bp | 21 bp |
|---|---:|---:|---:|---:|---:|
| SOL 2021 | 35 | 12 | 140,53 | 136,00 | 131,60 |
| SOL Dezember 2026 | 2 | 0 | 146,72 | 146,44 | 146,17 |
| ETH | 87 | 32 | 134,82 | 124,29 | 114,57 |
| XRP | 79 | 30 | 139,80 | 129,83 | 120,57 |
| DOT | 61 | 16 | 117,34 | 110,81 | 104,65 |
| WLD ab August 2023 | 73 | 31 | 153,33 | 143,24 | 133,81 |

Die Zusatzzeiträume waren hinsichtlich Datenabdeckung bereits bekannt. 2021 umfasst neun Einstiegstage, Dezember 2026 nur einen. Januar bis November 2021 verwenden zeitnahe Tardis-Derivate-Ticker für OI, bei fünf Kaskaden fehlt das Wertepaar. Im Dezember 2026 ersetzen Tagesarchive fehlende Monatskerzen. Die übrigen Märkte folgen dem Hauptzeitraum ab Verfügbarkeit. Gemeinsame Marktbewegungen begrenzen die Unabhängigkeit. Ein durchgehender Vorwärtstest steht aus.

Ungültige Liquidationswerte schließen ETH am 01.07.2024 und XRP am 01.06.2023 aus. Von elf unvollständig bewertbaren Kandidaten betrifft einer die gefilterte Positionsfolge bei XRP am 01.05.2022. Seine Belegungszeit bleibt erhalten, die Rendite fehlt. Das XRP-Ergebnis ist damit unvollständig. Keine offene Position erforderte eine Monatsendbewertung.

## WT166–175 · Ausführbarkeit und Konzentration

105 von 107 SOL-Einstiegen haben einen höchstens eine Sekunde alten Geld- und Briefkurs nach Börsen- und Empfangszeit. Bei allen 105 reichte die sichtbare Menge auf der benötigten Seite für das Modellvolumen. Median der Spanne 0,71 bp, medianer Preisnachteil gegenüber der Kerzeneröffnung 0,40 bp, maximal 3,09 bp. Für 02.08.2023 und 01.10.2023 fehlt ein passender Quote. Die Prüfung deckt weder die wirkliche Latenz noch die Ausstiege ab. Der Quote ersetzt keine Ausführung.

Ohne 2025 verbleiben 160,00 USDT und bei doppelten Kosten 147,64. Ohne die drei besten UTC-Einstiegstage verbleiben 166,25 bei einfachen Kosten. Die längste Verlustserie beträgt fünf. Die Einzeljahre 2022 und 2023 verlieren, 2024 bis November 2026 sind jeweils positiv. Tages- und Jahresausschlüsse entfernen abgeschlossene Trades ohne Neubelegung.

## WT176–180 · Reproduktion und unabhängige Kontrollen

Alle 701 SOL-Kandidaten stimmen bei Einstieg, Richtung, BTC-Änderung, Ausstiegszeit, Grund und beiden Renditen mit WT150 überein. [Claude #3803](https://github.com/Achi1984/meridian/blob/d4a7f43faa2f9a67f34f1615fae04e6b44d566aa/research/wt180-claude/path_ref.py) bestätigt die Auswahl auf 2.680 Kandidaten und 6.561 synthetischen Grenzfällen. [Copilot #3805](https://github.com/Achi1984/meridian/blob/8498df5232b7a0cf1a1cd9b43927e443f3615fc2/research/wt180-copilot/cost_ref.py) bestätigt alle drei Kostenrechnungen bei 2.669 auswertbaren Kandidaten bis auf weniger als 10⁻¹². Diese Kontrollen verwenden dieselben Eingabedaten und prüfen die Rechenlogik. Alle 14 lokalen Tests bestanden.

Im Verzeichnis research/wt180 mit Python 3.12 die sieben JSON-Dateien mit `sha256sum -c SHA256SUMS` prüfen, dann `python -m unittest discover` und `python report.py`. Für `python audit.py` die beiden verlinkten Referenzdateien auf PYTHONPATH bereitstellen. Die Marktdateien enthalten Monatsabdeckung und Kandidaten vor Belegung, t und exit in UTC-Millisekunden, p und q als Kurse, r und z als einfache und doppelte Kostenrendite. book.json enthält Zeitpunkt, Richtung, Menge, Alter in Mikrosekunden, Geld, Brief und beide Mengen. Für eine neue Erhebung in einer separaten Kopie je Markt `python run.py SOL` ausführen, entsprechend extra, ETH, XRP, DOT und WLD. Die Wiederholung hängt von den öffentlichen Binance- und Tardis-Archiven ab.
