# M14.86–90 · Was bleibt vom Momentum und vom Squeeze-Schutz?

**Keine Freigabe.** Der einfache 10-%-Preisstop bei jungen Shorts ist der beste der getesteten Ansätze. Er verliert im kombinierten Belastungstest 3.473,69 USDT. Das Konto fällt im Basisszenario zwischenzeitlich um 40,25 % vom Höchststand. 2024 und Januar bis November 2026 sind Verlustperioden.

[Plan vor Auswertung](https://github.com/Achi1984/meridian/issues/2456) · [Claude-Referenz](https://github.com/Achi1984/meridian/issues/2457) · [Stundenarchiv](https://github.com/Achi1984/meridian/actions/runs/51661000378). Historische Forschung auf bereits untersuchten Daten ab Dezember 2021 bis Ende November 2026 UTC. 2027 ist gesperrt.

## M14.86 und M14.88 · BTC-Phase

Momentum folgt ab D30 der Richtung von D−21 zu D−1. Pause streicht den Einstieg bei einer BTC-Veränderung von höchstens 5 % im Betrag zwischen D−31 und D−1. Aligned erlaubt nur Long darüber und Short darunter. Der nachträgliche [Abgleich ohne Positionsgrenzen und Stopps](events.csv) mit 100 USDT je Ereignis reproduziert +1.444,16 USDT aus #2455. Pause erhöht diese Summe auf +2.173,03. Im Kontomodell mit Stopps fallen alle drei Varianten bis 2024 unter die Mindestgröße eines weiteren Einstiegs. Die leeren Folgejahre sind kein Nachweis für Stabilität. Der Unterschied zum Ereignistest enthält auch Stopps, Größen und Platzvergabe.

## M14.87 · Short an D14, D30 und D60

Raw hält fünf Tage. Stop schließt beim ersten Anstieg um 10 % gegenüber Einstieg. Guard sperrt zusätzlich bei negativem letztem Funding am Vortag und steigendem OI von 00 bis 23:45 UTC oder fehlendem Wertepaar. Die Regel benutzt zwei Momentaufnahmen. Ein Squeeze selbst ist damit nicht identifiziert.

Der [nachträgliche Paarvergleich](matched.csv) hält alle 880 Einstiege der ungeschützten Kontrolle unverändert und vergibt keinen Platz neu. In 388 Fällen greift der Stop, davon verbessert er 165. Insgesamt +7.258,09 USDT Differenz. Im regulären Vergleich verändert sich zusätzlich die Platzbelegung. Beim schlechtesten Stop-Konto-Trade ZKP am 20.01.2026 beträgt der Nettoverlust 146,09 USDT inklusive 80,88 USDT Funding. Die Preisschwelle löste dort gar nicht aus. Ein Preisstop begrenzt die Gesamtkosten nicht.

## M14.89 und M14.90 · Konten und Belastung

| Variante | Trades | Netto | DD % | 2× | Ohne 2025 | Ohne Top-5-Wochen | Kombiniert |
|---|---:|---:|---:|---:|---:|---:|---:|
| Momentum |351|−4004|83,72|−4020|−4004|−7081|−6826|
| Pause |253|−4097|85,04|−4029|−4097|−6915|−6934|
| Aligned |244|−4011|84,88|−3999|−4011|−6922|−6571|
| Raw |880|1497|78,79|856|−860|−4345|−6437|
| Stop |1062|10228|40,25|8749|2547|4699|−3474|
| Guard |1005|6614|40,38|5213|896|1478|−4321|

[Alle 24 Läufe](results.csv) mit Einzeltrade-Stress, [Jahre](years.csv), [Alter](age.csv), [Phase](phase.csv), [Richtung](side.csv). Netto in USDT. 5.000 Startwert, vier Plätze mit 1.000 festem Nominal. Ein Platz je Symbol. Priorität nach durchschnittlichem Umsatz D−6 bis D−2, danach Symbol. Bei jedem Einstieg müssen bewertetes Eigenkapital und freie Plätze das gesamte gebundene Nominal einschließlich neuer Position und Eintrittsgebühr decken. Kein Nachschuss. Stündliche Bewertung zum Open inklusive Funding. Bei Preisberührung wird zum Stop oder bei schlechterer Eröffnung zum Open abgerechnet. Freigabe am folgenden Stundenwechsel. Regulärer Ausstieg nach 120 Stunden. Funding nach Einstieg bis einschließlich Austrittszeit. Geschätzte Kosten 7 oder 14 Basispunkte auf beide jeweiligen Nominale.

Für doppelte Kosten und ohne Einstiege 2025 jeweils neuer Kontolauf. Kombiniert entfernt aus dem teureren Lauf ohne 2025 zusätzlich die fünf besten positiven Einstiegswochen ab Montag. Das Entfernen der fünf Wochen oder Trades ist ein rechnerischer Abzug ohne Neubelegung. Deshalb kann dieser Stressverlust das Startkapital übersteigen.

Alle 3.111 vorselektierten Ereignisse haben 120 vollständige Stundenkerzen. Das erbt die Auswahl nach Datenvollständigkeit und möglichem Überleben bis zum Ausstieg aus #2455. Keine Tick-Reihenfolge, Börsenliquidation, Marginstaffeln oder garantierte Ausführung bei Sprüngen innerhalb einer Stunde. Besonders Raw kann unhandelbare Verluste erzeugen. Das Modell kennt keine Intrastunden-Drawdowns. Die Unterschiede sind explorativ.

## Reproduktion

Python 3.11+, numpy und pandas. Im Verzeichnis python -m unittest discover ausführen. Für die Stundenarchive fetch90.py mit Argument 0 bis 7 ausführen und hour.sha256 prüfen. Die historischen Fundingdateien extra0–7 aus #2329 und late0–7 aus #2455 gemäß [Anleitung](../m1485/README.md) verwenden. Dann jeweils mit den drei Verzeichnissen als Argumenten starten.

    python run90.py EXTRA LATE HOUR
    python matched.py EXTRA LATE HOUR

Die Kontrollfunktion von Claude prüft bei jedem geschützten Einstieg die erste Stopberührung und den Preis. trades_*.csv enthalten die Basisläufe. hour bezeichnet den Index der Stopstunde, 120 den Zeitablauf. paid ist der signierte Fundingaufwand, fee die Eintrittskosten in USDT. Kein Zugriff auf laufende Konten.
