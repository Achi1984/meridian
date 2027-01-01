# WT31–60 · Fehlausbrüche und Liquidationskaskaden

**Keine Aktivierung.** Auf keinem der zwei vorab festgelegten Portfolios bleibt eine Strategie im Jahreslauf zugleich nach einfachen Kosten, doppelten Kosten und ohne die drei besten Einstiegstage im Gewinn. Die Historie wurde schon für WT30 verwendet.

[132 Ergebniszeilen](results.csv) · [Regeln und Spalten](METHOD.md) · [Plan](PLAN.md) · [Archivlauf](https://github.com/Achi1984/meridian/actions/runs/53195254351)

## Jahresvergleich

Binance USD-M vom 1. Dezember 2025 bis 30. November 2026. Start je 150 USDT, 1 % Stopprisiko vor Kosten, modellierte Ausführungskosten und historische Funding-Sätze. Die Tabelle zeigt Endstände in USDT bei regulärer Nachbelegung.

| Regel | SOL, SUI, HYPE | ALGO, WLD, DOT |
|---|---:|---:|
| Ursprünglicher Ausbruch | 69,38 | 126,69 |
| Nach Rückkehr gegen den Ausbruch | 72,28 | 121,57 |
| Nach Rückkehr in Ausbruchsrichtung | 86,99 | 82,74 |
| Gegenrichtung mit angepasstem Ausstieg | 102,62 | 83,62 |
| Gegenrichtung mit BTC-, OI- und Fundingfilter | 138,13 | 132,43 |
| Gegen die Kaskade | 139,29 | 111,73 |
| In Richtung der Kaskade | 139,59 | 162,05 |
| Rückkehr nach Ausbruch mit Kaskade | 143,69 | 152,03 |

## Direkter Vergleich

Bei den gleichen 453 Rückkehrsignalen der ersten Gruppe endet die Gegenrichtung bei 97,49 und die Fortsetzung bei 97,35. Bei den gleichen 491 der zweiten Gruppe sind es 92,42 und 98,35. Der Unterschied zum normalen Betrieb entsteht durch andere Haltedauern und damit andere spätere Einstiegsmöglichkeiten.

Bei identischen Einstiegen verbessert der angepasste Ausstieg das erste Portfolio von 72,28 auf 107,98. Beim zweiten Portfolio sinkt es von 121,57 auf 96,96. Die Wirkung überträgt sich nicht.

In der Kaskadenstichprobe kehrt sich die bevorzugte Richtung zwischen den Gruppen um. Bei den gleichen 57 Einstiegen der ersten Gruppe stehen 155,86 gegen die Bewegung und 132,85 mit ihr. Bei den 60 der zweiten Gruppe sind es 118,79 und 163,05. Im regulären Betrieb mit der Bewegung brachten 63 Trades im zweiten Portfolio 162,05. Mit doppelten Kosten bleiben 152,81, ohne die drei besten Einstiegstage 140,32. Die separat gestarteten Halbjahre enden bei 169,97 und 143,01.

## Auffällige Einzelwerte

Nur zwei Einzelmarktmodelle liegen im Jahresvergleich bei allen drei Kosten- und Auslassungsrechnungen über 150. Die Auswahl erfolgte nach Sichtung aller Zeilen. SOL mit Kaskadenfortsetzung erreicht 166,75 bei 46 Trades, bei doppelten Kosten 159,77 und ohne drei beste Tage 150,72. ALGO mit Rückkehr und kombiniertem Filter erreicht 162,09 bei 22 Trades, 158,80 und 154,62. Diese Befunde dienen nur als Hypothesen. Keine weitere Schwellenanpassung. Für eine Bestätigung dieselben Regeln auf neuen, zeitlich getrennten Daten prüfen.

## Datenqualität

Alle sechs Altcoins und BTC haben jeweils 35.136 Kerzen inklusive Vorlauf. Für jeden Altcoin liegen 35.136 OI-Zeitpunkte vor. Die eine HYPE-Fundinglücke betrifft nur einen Trade der Einzelmarkt-Basis. Die 20.591 direkt beobachteten Liquidationsmeldungen verteilen sich auf 72 Coin-Tage, also zwölf gemeinsame Kalendertage. Kein durchgehender Liquidationsfeed. Die 1.101 erkannten Kaskadenbalken sind weder unabhängige Beobachtungen noch 1.101 mögliche gleichzeitige Trades.

Der Jahreslauf reproduziert die 785 WT30-Abschlüsse der Basis mit 296 Gewinnen und 69,379 USDT Endstand. Alle drei Cubrik-Kontrollendstände wurden lokal ebenfalls reproduziert. Das Jahresergebnis stammt aus dem GitHub-Lauf auf 16e24dc. Der temporäre Archivworkflow ist aus dem Vorschlag entfernt. Die Daten lassen sich mit replay.py neu einlesen.

## Gegenprüfung

14 lokale Tests bestanden. [Copilot #3734](https://github.com/Achi1984/meridian/blob/ee5f4df52fc8771095ad04ce85400b73a1b102e9/research/wt60-copilot/cascade_ref.py) stimmt bei 262.144 Mengen von Ereignissen überein, einschließlich Umordnung und Duplikaten. [Claude #3733](https://github.com/Achi1984/meridian/blob/7d62dacafb744e280868016b1cea166b19c22824/research/wt60-claude/failure_ref.py) stimmt für 7.812 Schlusskursfolgen einschließlich beider Richtungen und der Grenzen überein. Diese Vergleiche betreffen die beiden Signalregeln. Sie sind keine unabhängige Bestätigung der Renditen. Zum Wiederholen die beiden verlinkten Python-Module in ein separates Verzeichnis legen und dieses für reference_check.py über PYTHONPATH einbinden.
