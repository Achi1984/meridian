# M22.101–150 · Doppelte Signale, Verlustursachen und Absicherung

**Wir belassen Cash als Kontrolle für die freie Quote.** Keine untersuchte Beimischung schützt in beiden Fenstern zuverlässig. Der Vorteil der Short-Regel im älteren Fenster hängt an einer Woche. Beim wöchentlichen Fundinghandel übersteigen die Gebühren in allen 16 Rechnungen die Einnahmen aus Funding. Keine Änderung der Paperbots, keine Aktivierung und keine Verwendung von 2027.

[Vorabplan #3000](https://github.com/Achi1984/meridian/issues/3000) · [Journale](ledger101.md) · [Funding](funding.csv) · [Portfolios](portfolios.csv) · [Wochen](weekly.csv) · [15-Minuten-Bewertungen](marked.csv)

## 101–120 · Wie viele Entscheidungen stecken in den Abschlüssen?

Die 71 abgeschlossenen Long-Positionen aus dem festgeschriebenen Dezemberstand stammen von 17 der 25 untersuchten Konten. Nach Markt, Richtung und Signalzeit bleiben 33 Einstiege an 28 Zeitpunkten. Elf Einstiege erscheinen mehrfach. Zählen wir den Ausstieg mit, sind es 53 Kombinationen. Gleichzeitige Bewegungen verschiedener Märkte und zeitlich benachbarte Signale können weiterhin zusammenhängen.

Die [private Auswertung](diagnose101.py) teilt jede Ergebnisgröße durch das tatsächlich eingesetzte Nominalvolumen. Sie mittelt zuerst innerhalb des Einstiegs, dann über Einstiege. Bei den 71 Zeilen hat jeder Abschluss gleiches Gewicht. Bei den 33 Einstiegen zählen auch mehrfach getestete Signale nur einmal. Beide Rechnungen verzichten auf eine nachträgliche Auswahl des Ausstiegs. Die Werte sind durchschnittliche Ergebnisse pro Einsatz, keine Kontorenditen.

| Einheit | Negativ netto | Davon schon brutto negativ | Erst nach Gebühren negativ |
|---|---:|---:|---:|
| Abschluss | 46 von 71 | 45 | 1 |
| Einstieg | 21 von 33 | 20 | 1 |

Die Preisbewegung erklärt den überwiegenden Teil der beobachteten Verluste. Damit ist noch offen, ob Einstieg, Haltedauer oder Marktumfeld ausschlaggebend waren. Die Gruppenrechnung zerlegt den Mittelwert nach Symbol. Kontosummen in USDT bleiben separat. Beim Stress verdoppeln sich ausschließlich Gebühren bei unveränderter Menge. Der Vergleich zu Maker108 verlangt identische Signal- und Ausstiegszeit sowie gleichen Markt und gleiche Richtung. Für beide Körbe steht jeweils nur ein passendes Paar zur Verfügung. Derselbe Makerabschluss wird dabei zweimal verglichen. Daraus lässt sich kein belastbarer Ausführungsvorteil ableiten.

## 121–130 · Finanzierung und Preisdifferenz

Die bestehende M19.220-Regel kauft montags um 00:15 UTC BTC oder ETH am Spotmarkt und verkauft denselben Nominalbetrag als Perpetual. Nach sieben Tagen werden beide Seiten geschlossen. Die gefilterte Variante verlangt einen positiven Satz um 00:00 UTC. Die Kontrolle eröffnet jede vollständige Woche. Die Archive enthalten 1.794 Abrechnungen einschließlich Kostenvarianten. Der Preisbeitrag zerfällt in Änderung der Basis und Restmenge. Gleiche Anfangswerte gewährleisten keine exakt gleichen Stückzahlen.

Die Zahlen beziehen sich auf je 1.000 USDT, positive Regel und sieben Basispunkte je Seite. Im jüngeren Fenster verdient der BTC-Vergleich 93,05 USDT Funding bei 171,56 USDT Gebühren und endet mit −78,60 USDT. Für ETH sind es 92,65 USDT Funding, 159,59 USDT Gebühren und −67,42 USDT netto. Die tatsächliche Verfügbarkeit der Rate bis 00:15 ist eine Annahme. Der Open ersetzt den Markpreis. Simultane Füllung, Spread und Liquidation bleiben unbestätigt.

## 131–140 · Hilft die Short-Regel in Verlustwochen?

Die bestehende Short-Regel handelt in bestätigten Bärenphasen den stärksten Bruch des vorherigen 20-Tage-Tiefs für 24 Stunden. Ein Platz mit höchstens 200 USDT. Der M20.136-Kern bleibt identisch. Jede Woche zählt nach realisiertem Netto am Ausstieg. Wochen ohne Abschluss zählen mit null.

Bei einfachen Kosten hilft Short in einer von 18 negativen Wochen der älteren Cash-Kontrolle. Vom 9. bis 15. Mai 2022 machen +46,83 USDT aus −25,19 USDT einen Gewinn von 21,64 USDT. Ohne diesen Beitrag bleiben vom gesamten Short-Mehrwert von +26,55 USDT noch −20,29 USDT. Im jüngeren Fenster hilft Short in einer von 28 negativen Wochen und dreht keine ins Plus. In den fünf schwächsten Wochen der jüngeren Kontrolle liefert Short insgesamt null. Die Klassifikation der Wochen erfolgt nur zur Auswertung.

## 141–150 · Kapitalvergleich

Je 1.000 USDT Startkapital. Bis auf den vollständigen Defensivvergleich beginnen alle Varianten mit 80 % derselben Defensivstrategie. Die übrigen 20 % bleiben unverzinst oder gehen an Short, BTC und ETH zu gleichen Teilen innerhalb der Fundingquote oder zur Hälfte an Short und zur Hälfte an beide Fundingpositionen. Die Unterkonten laufen getrennt. Es gibt keine Überträge. Alle Gebühren sind proportional. Die Wochenreihen beruhen auf derselben linearen Skalierung wie die Anfangsbeträge.

| Variante | 2022–23 netto | 2024–26 netto | 2024–26 doppelte Kosten | Max. Rückgang 2024–26 bei einfachen Kosten |
|---|---:|---:|---:|---:|
| 100 % defensiv | +69,96 | +799,75 | +732,20 | 8,19 % |
| 20 % Cash | +55,97 | +639,80 | +585,76 | 6,71 % |
| 20 % Short | +82,51 | +605,63 | +544,49 | 7,78 % |
| 20 % Funding | +43,37 | +625,20 | +542,21 | 6,72 % |
| 10 % Short und 10 % Funding | +62,94 | +615,41 | +543,35 | 7,25 % |

Nettobeträge in USDT über das jeweilige Fenster, keine Jahresrenditen. Start jeweils am 29. Januar 2022 und 2024. Ende am 31. Dezember 2023 bzw. 30. November 2026 UTC. Die Kennung OKX bezeichnet das jüngere Fenster der M20-Vergleiche. BTC- und ETH-Funding nutzt in beiden Fenstern Binance-Daten. Die Mischung setzt getrennt finanzierte Konten voraus. Keine nachträgliche Börsenauswahl.

Die Zusatzprüfung bewertet offene Positionen alle 15 Minuten mit Ausstiegsgebühren und bis dahin angefallenem Funding. Zwölf gemeinsame Bewertungszeitpunkte fehlen im älteren Fenster, keiner im jüngeren. Fehlende Preise werden nicht fortgeschrieben. Ein Beispiel für den Unterschied der Messungen liefert die Cash-Kontrolle im jüngeren Fenster mit 2,50 % Rückgang nach realisierten Wochenabschlüssen und 6,71 % bei Viertelstundenbewertung. Auch letztere kann Bewegungen innerhalb einer Kerze übersehen.

Der Vergleich verwendet je Seite sieben und 14 Basispunkte. Er zieht 10.000 gepaarte Stichproben zyklischer Vierwochenblöcke mit Startwert 22101. Die Intervallgrenzen gelten für den mittleren wöchentlichen Nettovorteil in USDT gegenüber Cash. Zusätzlich müssen das gesamte Plus gegenüber Cash und der Nettogewinn nach Abzug der fünf besten positiven Wochen in jedem Fall positiv sein. Positionen werden dabei nicht neu dimensioniert. Dies gilt auch für die Funding-Tabelle, deren ältere Fassung teils negative Wochen entfernte. Die Spalte passed bezeichnet nur diese Vorprüfung. Die bisherigen Freigabehürden gelten weiter. Keine Alternative besteht die Vorprüfung durchgehend.

## Reproduktion

Python 3.11 mit NumPy und pandas. Absolute Pfade für OLD mit den M19-Modulen, DATA mit deren Archiv und PREV mit den vier eingefrorenen defensiven Handelslisten aus #2949. Im Modulordner ausführen.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
python diagnose101.py "$SNAPSHOT"
```

Der letzte Befehl nutzt separat den privaten Stand aus [M22.51](../m2251/paper51.md). Die privaten Journale und die Konsolenausgabe bleiben außerhalb des Repositories. Historische und operative Daten fließen in getrennte Prüfungen ein.

[Claude #3001](https://github.com/Achi1984/meridian/actions/runs/52120640506) prüft die Gleichgewichtung der 33 Einstiegssignale. [Copilot #3003](https://github.com/Achi1984/meridian/pull/3003) prüft die 20 Vergleiche der Verlustwochen. Der historische Lauf gleicht zwölf Vorgängerfälle und die Endwerte aller 20 Kombinationen mit der Viertelstundenrechnung ab.
