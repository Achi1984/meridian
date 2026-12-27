# M22.01–50 · Wie viel Platz braucht die nächste Kernorder?

**Die Reservierung reduziert die Konzentration in allen 16 Fällen, kostet aber in jedem Fall Endkapital gegenüber dem bisherigen Monatslimit.** Die Differenz liegt zwischen 6,87 und 48,98 USD bei 1.000 USD Startwert. Nur in acht Fällen fällt auch der maximale Rückgang geringer aus. Wir belassen RE134, die ursprüngliche Mischung und das Monatslimit als Vergleichsmaßstäbe. Keine Strategie wird für 2027 freigegeben.

[Vorabplan #2990](https://github.com/Achi1984/meridian/issues/2990) · [Vorgänger](../m21151/README.md) · [Gesamtvergleich](summary.csv) · [Einzelfälle](cases.csv) · [Krisen](crises.csv)

## 01–10 · Reservierung vor dem Kauf

Am 2. Januar 2020 plant der RE134-Kern 25 % seines Werts für GLD. Für den Satelliten bleiben damit 400 − 150 = 250 USD vor Gebühren. Das Ziel sinkt von 100 % auf 62,5 % des Satelliten. Nach Gebühren kauft er für 249,73 USD. Der Anteil beider Goldpositionen beträgt zum Tagesende 39,19 % statt 54,17 %. Schon im Januar steigt er auf 40,04 %.

Januar 2020 bis November 2026 bei normalen Kosten, zwei Tagen Signalabstand und erster Kerneröffnung. Die Tageszahlen beziehen sich auf 1.736 gemeinsame Bewertungen.

| Regel | Netto p.a. | Max. Rückgang | Größtes Gewicht | Tage über 40 % | Davon am Monatstermin |
|---|---:|---:|---:|---:|---:|
| Original | 10,35 % | 12,27 % | 55,04 % | 586 | 27 |
| Bisheriges Monatslimit | 10,58 % | 11,65 % | 55,04 % | 362 | 16 |
| Reservierung | 10,32 % | 11,55 % | 42,90 % | 192 | 6 |

Die Spitze mit Reservierung entfällt auf GLD am 20. Oktober 2025. Kursbewegungen, zeitlich versetzte Ausführungen und Gebühren können das Ziel überschreiten. Es findet kein täglicher Zwangsverkauf statt. QQQ und SPY gelten als eigene Instrumente, Überschneidungen ihrer Aktien bleiben bestehen.

[136 zusätzliche Kürzungen](orders22.csv) unter 1.048 Monatsentscheidungen. Die Regel reserviert den höheren Wert aus Vortagsbestand und geplanter Position. Für die drei ETFs gilt bei einer Kernumschichtung je ein Drittel der geplanten ETF-Quote multipliziert mit dem Kernwert vom Vortag. Dabei zählt auch die Liquidität der BTC-Teilstrategie zum Kernwert. Für BTC gilt das geplante Dollarziel. Ohne Umschichtung zählt nur der Bestand. Beide Kerneröffnungen werden vorab berücksichtigt. Der Satellit nutzt höchstens den positiven Rest bis 40 % des bisherigen Gesamtwerts. Signale und Bestände stehen vor der Ausführung fest.

## 11–30 · Rangliste und Paperbetrieb

Die [historische Rangliste](history.md) bündelt 93 Einträge aus sieben getrennten Vergleichsgruppen. Sie erfasst die archivierten RE-, M20- und M21-Vergleiche mit einheitlichen Kennzahlen je Gruppe. Die 96 neuen M22-Fallzeilen enthalten auch wiederholte Kontrollen und stehen separat. Die Rangliste bildet keinen vollständigen Katalog sämtlicher parallel laufender Experimente.

Der [Paperabgleich](paper.md) prüft ALGO 240 gesondert. Er bestätigt vier Abrechnungen. Zeitgleiche unabhängige Ausführungskurse fehlen. Für die 60/40-Regeln fehlt ein entsprechendes Journal. Die Paperdaten beeinflussen weder die Rangfolge noch die Modellwahl.

## 31–40 · Aufteilung von 1.000 USD

Die Mischung startet mit 600 USD im Kern und 400 USD im Trend-Satelliten. Keine Überträge, keine Kreditaufnahme. Die beiden Einzelstrategien werden separat mit 1.000 USD simuliert, damit Fixkosten korrekt anfallen. Die Bargeldkontrolle hält die zusätzlichen 400 USD unverzinst.

| Variante | Schwächste Jahresrendite | Größter Rückgang | Fälle mit allen Kriterien |
|---|---:|---:|---:|
| RE134 | 9,07 % | 10,13 % | Referenz |
| Kern und Bargeld | 5,53 % | 6,57 % | 0/16 |
| Satellit allein | 11,68 % | 22,65 % | 0/16 |
| Original | 9,19 % | 13,91 % | 4/16 |
| Monatslimit | 9,48 % | 12,60 % | 4/16 |
| Reservierung | 9,22 % | 12,51 % | 2/16 |

Extremwerte können aus verschiedenen Fällen stammen. Die täglichen Renditen der beiden Teile korrelieren bei Reservierung mit 0,49 bis 0,63. Im jüngeren Basisfall entfallen 47,39 % der Varianz auf den Satelliten. Der Satellit allein erzielt in jedem Fall mehr Endkapital als die ursprüngliche Mischung, überschreitet aber jedes Mal die Verlustgrenze. Ein unabhängiger zweiter Ertragstreiber ist damit nicht belegt.

## 41–50 · Entscheidung und Grenzen

Die [Regeln aus M21](../m21151/README.md) gelten unverändert. Januar 2016 bis Dezember 2019 sowie Januar 2020 bis 30. November 2026, einfache und doppelte Kosten, Signal zwei oder drei gemeinsame Tage zurück, erste oder zweite Kerneröffnung. Die abhängigen Fälle verwenden verschiedene Schlusszeiten für BTC und US-ETFs. Der 4. September 2020 fehlt. 2027 bleibt gesperrt.

Jeder Fall muss mindestens 12 % annualisiert nach Kosten erreichen, unter 15 % maximalem Rückgang bleiben und nach Abzug der fünf besten positiven Monatsgewinne ohne Neugewichtung im Plus liegen. Zusätzlich muss die untere 95-%-Grenze des mittleren monatlichen Nettovorteils gegen RE134 positiv sein. Gepaarter Bootstrap mit 10.000 Ziehungen und Startwert 2151. Ergänzend zyklische Dreimonatsblöcke gegen RE134, Original und für die Reservierung auch gegen das Monatslimit.

Die Reservierung besteht ausschließlich im jüngeren Fenster bei drei Tagen Signalabstand und einfachen Kosten für beide Kerneröffnungen. Im jüngeren Basisfall liegt das Dreimonatsintervall gegenüber dem Monatslimit zwischen −0,0391 und −0,0045 Prozentpunkten pro Monat. Im ersten Quartal 2020 verliert die Reservierung 2,08 % gegenüber 1,63 % mit Monatslimit. 2022 verlieren beide rund 7,74 %. Eine weitere Anpassung anhand dieser Ergebnisse unterbleibt.

## Reproduktion

Python 3.11 mit NumPy, pandas und PyArrow. DATA als absoluten Pfad zum archivierten Ordner research/re131140 aus #2898 exportieren. Im Modulordner ausführen.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```

Die Prüfung vergleicht 32 Vorgängerfälle und berechnet die Kennzahlen von 48 gemischten Depotverläufen unabhängig nach. Der private Paperabgleich läuft separat nach der Anleitung in paper.md.

[Claude #2991](https://github.com/Achi1984/meridian/actions/runs/52117147740) liefert die Referenz für 1.048 Monatsentscheidungen. [Copilot #2993](https://github.com/Achi1984/meridian/pull/2993) prüft 48 Korrelationen anhand der täglichen Renditen der getrennten Konten.
