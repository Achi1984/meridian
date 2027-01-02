# TTF301–330 | TTF135 und Portfolio-Kelly

Vorabplan #3939, Basis #3938. Ergebnis für Meridian vom 02.01.2027. TTF135 als Vergleich beibehalten. Kein belastbarer Zusatznutzen von Viertel-Kelly. Alle Perioden sind bekannte Entwicklungsdaten. Keine Aktivierung.

## 301–310 | Unabhängige Rechnung und Konzentration

audit.py berechnet aus den geprüften Tageskursen eigene Signale und führt Positionen in Geldwerten. Keine alten Simulationsfunktionen. Die 261 Wochenflags werden aus den archivierten Funding- und OI-Aggregaten aus #3834 nachgerechnet. Kein zweiter Marktdatenanbieter. Übereinstimmung mit #3938 an je 1826 Tagesschlüssen innerhalb 0,00000006. Alle sechs Endwerte und Tagesrückgänge gegen TTF180 geprüft.

| 1000 USDT ab Januar 2022 bis Ende 2026 | 7 bp | Tages-DD | 21 bp | 21 bp + 24 h | Ohne beste 1 / 3 / 5 Wochen |
|---|---:|---:|---:|---:|---:|
| Original | 3155,56 | −26,39 % | 2879,62 | 2661,94 | 2480,64 / 1690,07 / 1268,03 |
| Zweiter Korb | 1612,47 | −22,82 % | 1484,27 | 1470,02 | 1311,58 / 908,28 / 714,90 |

Nettojahre im Original 0,00 %, +79,13 %, +81,39 %, +12,31 %, −13,53 %. Beste Wochen zur Diagnose auf null gesetzt, einschließlich möglicher Schlussrumpfwoche. BTC ist beiden Körben gemeinsam.

## 311–320 | Referenzen und Allokation

234 volle Bewertungswochen vom 04.07.2022 bis 27.12.2026 nach 26 Vorwochen. TTF135 endet bei 3155,56, BTC passiv bei 2547,82 und ETH bei 1467,76. Mit wöchentlich aktualisiertem Verhältnis der historischen Standardabweichungen TTF135 zu BTC bzw. ETH, gedeckelt bei eins, ergeben sich 1689,29 und 1200,91. Bei 7 bp. TTF135 allein mit Viertel-Kelly 1120,37 gegenüber 1380,88 bei konstant 25 %. Wochenschlussrisiken in audit.json unterschätzen mögliche zwischenzeitliche Verluste.

Für jede Woche das mittlere log(1 + r·w) der 26 vollständig abgeschlossenen Vorwochen maximieren. Keine Shorts, Summe höchstens eins, Rest Cash ohne Zinsen. Lineare Optimalitätslücke maximal 1e-6. Die Zielquoten betragen ein Viertel dieses Optimums. Keine Suche nach Fenster, Faktor oder bester Kombination. Die Schätzung kennt interne Nettorenditen. Zusätzliche Kosten auf absolute Wertänderungen nach Kursdrift und nach Gebühren fallen im Test an, auch bei Einstieg und Endverkauf. Gegenproben mit 25 %, 100 % sowie der jeweiligen Kelly-Gesamtquote gleich verteilt. Copilot #3943 Stand 0c42ee399b69099c067695315ae957576d41659c bestätigt alle 24 Endwerte des Viererportfolios centgenau.

## 321–325 | Gemeinsame Historie

Je 47 Wochen ab erstem UTC-Montag, 26 zum Schätzen und 21 zum Bewerten. Jährlicher Neustart mit 1000 Recheneinheiten wegen fehlender Dezember. USD und USDT rechnerisch gleichgesetzt. Keine durchgehende Rendite oder Hochrechnung. Jede Zweierkombination mit TTF135 sowie alle Kontrollen stehen in joint.json. weights.csv protokolliert die Quoten des Viererportfolios.

| Jahr | TTF135 fest 25 % | Vierer fest 25 % | Viertel-Kelly | Gleich bei Kelly-Einsatz | Wochen-DD Kelly / fest 25 % | Stress Kelly / fest 25 % |
|---|---:|---:|---:|---:|---:|---:|
| 2024 | 1063,41 | 1021,48 | 973,36 | 1021,48 | −3,28 / −0,78 % | 974,34 / 1013,21 |
| 2025 | 1042,15 | 1015,28 | 1003,21 | 1015,28 | −1,22 / −0,34 % | 999,42 / 1007,71 |
| 2026 | 965,68 | 992,27 | 990,91 | 991,41 | −1,00 / −0,92 % | 990,07 / 985,60 |

Gleichverteilung dämpft 2026 den Verlust, reduziert aber auch die TTF135-Quote auf 6,25 %. Das trennt Diversifikation und geringeres Risiko nicht eindeutig. Stress 2026 ist die einzige der sechs Perioden mit Vorteil gegenüber festen 25 % für Kelly.

## 326–330 | Grenzen und nächste Prüfung

- TTF135 und zusätzliche Portfolio-Umschichtung je 7/21 bp. ALGO120 und WLD aus PF111 mit je 10 % Strategienominal je Trade, 11/33 bp je Seite und unverändertem Funding. 267 und 1211 Trades. Summierte realisierte Ergebnisse je Woche. Bei 32 von 63 Bewertungsstarts laufen Positionen über die Grenze. Eine neue Quote kann dadurch Gewinne oder Verluste aus früher eröffneten Trades erhalten. Kein handelbares Kontomodell.
- RE134 gemäß QT01 mit einer Sitzung Verzögerung und monatlichem 5-%-Volatilitätsziel, 10/25 bp Anpassungskosten zusätzlich zum jeweiligen TS61-Pfad. 106 Referenzintervalle geprüft. Letzter ETF-Schluss drei bis vier Kalendertage vor Montag, kein belegter Ausführungskurs.
- Für eine spätere Freigabe das 52-Wochen-Protokoll aus ../ttf300/FORWARD.md beibehalten. Zusätzlich offene Stückzahlen samt Einstiegskapital, Bewertung vor Umschichtung, Funding, nächste handelbare ETF-Quote, Zeit und Tiefe der tatsächlichen Angebote sowie USD/USDT erfassen. Nur lückenlose gemeinsame Wochen bewerten. Keine rückwirkende Änderung offener Trades. Vergleichsregeln einfrieren. Kein Dienst gestartet.

## Reproduktion

Im Ordner research/ttf330 mit NumPy 2.3.5, pandas 2.2.3 und SciPy 1.17.0. Für die vollständige Rechnung die elf Tagesdateien gemäß ../ttf300 unter data/ bereitstellen. python audit.py schreibt nav.csv und audit.json. Für den Portfolioteil genügen die enthaltenen Tabellen. python portfolio.py und python -m unittest ausführen. Für die erneute Ableitung der zwei externen Tabellen die git show Befehle in legs330.py und extract_re134.py verwenden und die Skripte starten. Hash-Abweichungen oder fehlende Kalenderdaten abbrechen lassen.
