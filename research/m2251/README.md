# M22.51–100 · Was schützt bei gemeinsamen Verlusten?

**RE134 bleibt die Vergleichsbasis.** Keine Alternative erfüllt bei gleichem geplanten Risiko die Kriterien in allen acht Fällen. Die Mischung mit Monatslimit begrenzt einige Verluste, bringt aber nur in zwei Fällen mehr Endkapital als der Kern allein. Für diese beiden Fälle sind einfache Kosten und derselbe Signalabstand ausschlaggebend. Keine Aktivierung.

[Vorabplan #2995](https://github.com/Achi1984/meridian/issues/2995) · [Vorstudie](../m22/README.md) · [Zusammenfassung](summary.csv) · [Alle Fälle](cases.csv) · [Gemeinsame Verluste](pairs.csv) · [Krisen](crises.csv)

## 51–60 · Kosten und Ausführung

Der [Journalabgleich](paper51.md) und die [zusätzliche Ausführungsprüfung](other51.md) umfassen 25 Paper- und Vorwärtstestkonten sowie die Volumen- und Schattenreihe. Die ersten 25 Konten enthalten 71 Abschlüsse, die beiden zusätzlichen Reihen 23. Alle Abrechnungen lassen sich aus den protokollierten Größen nachvollziehen. Die 32 Einzelmarktabschlüsse beruhen auf zwölf verschiedenen Kombinationen aus Markt und Einstiegszeit. Gemeinsame Signale und alternative Ausstiege dürfen nicht als getrennte Ertragsquellen gezählt werden.

Die Sichtung umfasst auch die übrigen 38 Einträge des privaten M21-Inventars. 16 weisen sowohl Kosten als auch Funding separat aus, drei nur Kosten und 19 keines der beiden Felder. Diese Übersicht umfasst ältere Stände und Beobachtungen. Ein fehlender Wert bleibt unbekannt. Für diese 38 Einträge gilt ausschließlich die Prüfung der Feldabdeckung. Privat mit `python coverage51.py "$INVENTORY"` nachrechnen. Die Journalprüfungen stehen in den verlinkten Anleitungen. Kein privater Export ist Teil des Entwurfs.

Abrechnung, Ausführbarkeit und reale Zahlung sind getrennt zu beurteilen. Die geprüften Kurse und Gebühren stammen aus Simulationen. Bei Maker108 sowie den beiden 5.000er-Körben liegt der Bruttoertrag bereits unter null. Die Volumen- und Schatteneinstiege treffen die dokumentierte Buchseite, die Beobachtung erfolgt aber mehrere Minuten nach dem Signal. Keine Aussage über echte Füllungen. Dezember 2026 dient ausschließlich der Betriebsprüfung.

## 61–70 · Gemeinsame Verluste

Januar 2020 bis November 2026, einfache Kosten, zwei Tage Signalabstand, erste Kerneröffnung. Von 1.736 gemeinsamen Bewertungen waren 769 für RE134 negativ. Die letzte Spalte misst den mittleren Tagesertrag des Vergleichs an diesen 769 Tagen.

| Vergleich zu RE134 | Korrelation | Beide negativ | Gemeinsame Verlustmonate von 83 | Rendite bei Kernverlust |
|---|---:|---:|---:|---:|
| RE141 | 0,999999 | 767 | 28 | −0,378 % |
| 60/40 mit Monatslimit | 0,908 | 678 | 25 | −0,351 % |
| Trend-Satellit | 0,635 | 480 | 16 | −0,358 % |
| GLD | 0,547 | 498 | 22 | −0,446 % |

RE141 ändert vor allem die Verzinsung des freien ETF-Kapitals. Der Mix enthält den Kern selbst. GLD ist schon Teil des Kerns. Eine niedrigere Gesamtkorrelation hat hier die Verluste an schwachen Kerntagen nicht verhindert. Die Paarprüfung umfasst alle zehn Kombinationen je Fall. Die USDT-Journale bleiben wegen anderer Zeiträume, Bewertungszeitpunkte und fehlender gemeinsamer Umrechnung getrennt.

## 71–90 · Kapital und Risiko

Alle Vergleiche starten mit 1.000 USD. Der Kern RE134, der Trend-Satellit und das bisherige Monatslimit entsprechen der Vorstudie. Die beiden neuen 50/50-Vergleiche kombinieren den Kern mit einem Kauf von GLD bis zum Ende oder mit dem Satelliten ohne gemeinsames Limit. Keine Transfers. Die Goldposition zahlt dieselben Gebühren wie die anderen ETFs beim Kauf und Verkauf.

Die erste Rechnung setzt das gesamte Kapital ein. Für die zweite bestimmen wir je Kosten- und Zeitfall die Stichprobenvolatilität der täglichen Gesamtrenditen 2016–2019, annualisiert mit der Wurzel aus 252. Das niedrigste der fünf Ergebnisse ist das gemeinsame Risikoziel. Der Startanteil ergibt sich aus Ziel geteilt durch eigene Volatilität. Die übrigen Mittel bleiben unverzinst. Die Simulation berechnet die Positionen und Fixkosten bei diesem Startbetrag neu. Kein Hebel und keine spätere Anpassung der Anfangsaufteilung.

Im jüngeren Basisfall beträgt die geplante Volatilität für alle 5,38 %. Die tatsächliche Schwankung hängt von Kursverlauf, Fixkosten, den Gewichten im Zeitverlauf und geänderten Marktbedingungen ab.

| Ansatz | Zugewiesen in USD | Realisierte Volatilität | Netto p.a. | Maximaler Rückgang |
|---|---:|---:|---:|---:|
| RE134 | 1.000,00 | 8,28 % | 9,59 % | 10,02 % |
| Satellit | 378,79 | 6,09 % | 5,40 % | 9,88 % |
| 60/40 mit Limit | 707,18 | 6,66 % | 7,77 % | 9,01 % |
| 50/50 mit GLD | 747,32 | 10,72 % | 8,72 % | 22,14 % |
| 50/50 mit Trend | 574,57 | 6,33 % | 6,38 % | 9,23 % |

## 91–100 · Entscheidung

Das Monatslimit verliert bei gleichem geplanten Risiko im ersten Quartal 2020 im Basisfall 1,25 % gegenüber 3,59 % im Kern. Im Jahr 2022 sind es 5,97 % gegenüber 6,51 %. Die entgangene Rendite über den gesamten Zeitraum beträgt rund 1,82 Prozentpunkte jährlich. In allen acht Fällen unterschreitet jede risikogewichtete Alternative mindestens eine Hürde.

Die unveränderten Kriterien sind mindestens 12 % annualisierte Nettorendite, weniger als 15 % maximaler Rückgang, positives Netto nach Abzug der fünf besten positiven Monatsgewinne ohne Neugewichtung und eine positive untere 95-%-Grenze für den mittleren monatlichen Vorteil gegenüber RE134. Gepaarte Ziehungen mit Zurücklegen, 10.000 Durchgänge, Startwert 2151. Ergänzend zyklische Dreimonatsblöcke. Bei vollem Kapitaleinsatz bestehen das Monatslimit und die unbeschränkte 50/50-Trendmischung je vier von acht Fällen. Die gemeinsame Risikovorgabe lässt davon keinen übrig.

Die Zeiträume sind aus der Entwicklung bekannt. Acht Kombinationen aus normalen und doppelten Kosten, zwei oder drei Tagen Signalabstand und erster oder zweiter Kerneröffnung sind abhängig. Für einige Kontrollen haben einzelne Einstellungen keine Wirkung. BTC und US-ETFs haben unterschiedliche Schlusszeiten. Der 4. September 2020 fehlt im gemeinsamen Kalender. 30. November 2026 ist der letzte historische Tag. 2027 bleibt gesperrt.

## Reproduktion

Python 3.11 mit NumPy, pandas und PyArrow. DATA als absoluten Pfad zum archivierten Ordner research/re131140 exportieren. Die archivierten Nachbarordner einschließlich research/re141150 müssen vorhanden sein. Im Modulordner ausführen.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```

Der Lauf überprüft 48 Fälle der Vorstudie und vier jüngere RE141-Endwerte. Die privaten Journale sind separat zu prüfen.

[Claude #2996](https://github.com/Achi1984/meridian/actions/runs/52118890899) prüft 160 paarweise Verluststatistiken. [Copilot #2998](https://github.com/Achi1984/meridian/pull/2998) berechnet die 40 Startgewichte in acht Gruppen mit unabhängiger Varianzrechnung.
