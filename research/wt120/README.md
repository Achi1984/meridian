# WT91–120 · Nach einer Liquidationskaskade

**Keine Freigabe.** Die vorab festgelegte Gegenbewegung bei sinkendem Open Interest und nachlassendem Taker-Druck verliert im gemeinsamen Konto 24,25 %. Bei identischen Einstiegen sind Fortsetzung und Umkehr im gemeinsamen Portfolio fast gleich schwach. Keine Handelsregel wurde nach dem ersten Lauf neu eingestellt.

[Prüfplan](PLAN.md) · [Methode](METHOD.md) · [216 Ergebnisse](results.csv) · [Limitvergleich](attribution.csv) · [Unsicherheit](uncertainty.csv)

## Was die beiden Filter beitragen

Endstände in USDT ab je 150 mit modellierten Handelskosten und historischen Fundingzahlungen. Januar 2022 bis November 2026. Nur Kaskaden an den Monatsersten sind beobachtet. SOL und ALGO werden separat und in einem Konto mit höchstens einer Position ausgewertet.

| Aktive Gegenbewegung | SOL | ALGO | Gemeinsam |
|---|---:|---:|---:|
| Kaskade ohne weitere Filter | 85,88 | 136,05 | 97,52 |
| Nur OI-Abbau | 114,61 | 161,52 | 109,25 |
| Nur nachlassender Druck | 104,93 | 141,48 | 116,14 |
| Beide Bedingungen | 121,91 | 159,04 | 113,62 |
| Beide plus relative Stärke | 145,45 | 158,19 | 151,40 |
| Beide plus Funding-Extrem | 137,97 | 161,25 | 141,26 |

Die Kombination verbessert SOL gegenüber beiden Einzelbedingungen, bleibt aber unter dem Startkapital. Bei ALGO war der OI-Rückgang allein ertragreicher. Die ALGO-Kombination mit 72 Trades fällt bei doppelten Kosten auf 148,69 und ohne die drei besten Einstiegstage auf 146,70. Der zusätzliche Fundingfilter bleibt mit 32 Trades ohne die drei besten Tage bei 150,14. Diese 14 Cent Vorsprung reichen bei der Anzahl getesteter Varianten nicht für eine belastbare Aussage.

## Warum der Einstieg entscheidend ist

- **SOL.** In Kaskadenrichtung entstehen bei regulärer Nachbelegung 182,13 aus 150. Doppelte Kosten reduzieren den Endstand auf 146,40. Bei den gleichen 194 Einstiegsterminen endet die Fortsetzung bei 149,30 und die Gegenbewegung bei 141,54. Der Gewinn verschwindet, sobald beide Seiten auf denselben nächsten Einstieg warten.
- **ALGO.** Die Limitvariante erreicht 167,56 mit nur 22 modellierten Füllungen aus 82 Versuchen. Bei den gleichen 71 Chancen endet die aktive Variante bei 160,80 und die passive bei 157,24. Nur 18 Limits wurden gefüllt. Auf diesen 18 gemeinsamen Trades beträgt der Vorteil der passiven Ausführung 0,93 USDT. Unter den 53 entfallenen Trades sind 23 Gewinner und 30 Verlierer. Zusammen hätten sie isoliert aus 150 rund 154,30 gemacht.
- **Gemeinsames Konto.** Mit beiden Filtern enden 243 aktive Gegenpositionen bei 113,62. Der größte Rückgang beträgt 27,80 % zwischen abgeschlossenen Positionen. Mit regulärer Nachbelegung erreicht die Fortsetzung 174,25. Im direkten Vergleich auf denselben 191 Einstiegen ergeben sich 142,44 in Gegenrichtung und 142,43 in Kaskadenrichtung. Beide Varianten haben dabei 77 Gewinne. Die direkte Gegenprobe wartet jeweils auf beide Ausstiege. Sie misst den Richtungseffekt unter einer gemeinsamen Belegungsregel.

Die zusätzliche Ausführungsdiagnose zerlegt genau die paarweise reservierten Versuche. Eine nachträgliche Wiederholungsrechnung zieht 10.000-mal beobachtete Kalendermonate mit Zurücklegen und wertet die beiden Ausführungen gemeinsam aus. Die mittleren 95 % der Endstandsdifferenz Limit minus aktiv reichen bei SOL von −18,67 bis +54,59 und bei ALGO von −31,66 bis +20,83 USDT. Beide Bereiche enthalten null. Das ist eine Sensitivitätsprüfung unter der Annahme austauschbarer Monate. Sie erfasst weder alle Marktphasen noch die Modellunsicherheit der Ausführung.

## Daten und Prüfnachweis

[Hauptlauf](https://github.com/Achi1984/meridian/actions/runs/53197645595) · [Ausführungsdiagnose](https://github.com/Achi1984/meridian/actions/runs/53197863543)

- SOL umfasst 41.379 direkte Meldungen an 59 Monatsersten und 1.948 Kaskadenbalken. ALGO umfasst 5.276 Meldungen an 58 Monatsersten und 277 Kaskadenbalken. Die ALGO-Datei vom 1. August 2024 wurde wegen eines ungültigen Nominalwerts vollständig ausgesondert. Alle 2.225 Kaskaden hatten beide OI-Messpunkte. 701 bei SOL und 90 bei ALGO erfüllten beide Bedingungen.
- Alle vier Preisreihen umfassen 172.512 Viertelstunden einschließlich Vorlauf. Die Eingangsprüfung erfasste je sieben flache Nullumsatzbalken bei SOL, ALGO und ETH, zwölf bei BTC. Keine fehlenden Fundingtermine. Ein gemeinsamer Versuch der primären aktiven Rechnung musste ausgeschlossen werden. Die Daten stammen aus historischen Archiven, ohne reale Ausführungsbestätigungen.
- 1.581 auswertbare aktive Einzelabrechnungen beider Richtungen vor der Belegung stimmen mit dem WT60-Modell in Ausstiegszeitpunkt, Nettorendite und Kostenstress überein. Das sind keine 1.581 unabhängigen Trades. Die zweite Rechnung reproduzierte beide paarweisen Limitvergleiche. Eingabedateien und Ergebnisse wurden per SHA-256 mit den Protokollen abgeglichen.

## Gegenprüfung

[Claude #3761](https://github.com/Achi1984/meridian/blob/d8e3dcc8f84c6833a98ed84954ce3e314c7b9f0a/research/wt120-claude/pressure_ref.py) hat die beiden Merkmale unabhängig berechnet. [Copilot #3763](https://github.com/Achi1984/meridian/blob/08e1fef1a057674c2e02a615722337086f5c5d69/research/wt120-copilot/passive_ref.py) hat die Limitbedingung geprüft. Alle 2.225 Ereignisbalken stimmen bei den jeweiligen Merkmalen und der hypothetischen Füllung überein. 4.158 weitere Grenzfälle für Druck und OI sowie 14 lokale Tests bestanden. Das bestätigt die Rechenregeln. Der historische Gewinn ist damit nicht unabhängig bestätigt.
