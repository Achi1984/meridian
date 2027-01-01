# Guide160 · BTC-Abwärtsphasen, Liquidationen und Portfoliorisiko

**Forschungsstand, keine Regeländerung.** [Prüfplan #3638](https://github.com/Achi1984/meridian/issues/3638) · [50 Einzelprüfungen](Ergebnisse.md) · [Kontrollrechnung](control.txt). Bekannte Daten, Mehrfachvergleiche und überlappende Gruppen. Die IDs sind Auswertungen und enthalten auch Referenzen und Differenzen. Kein unabhängiger Erfolgsnachweis.

## GT51–70

1.990 historische Trend-Trades auf 20 Märkten von Januar 2024 bis November 2026 aus [Guide110](../guide110). Summe in Einheiten des ursprünglichen Risikos R, keine Kontorendite. Je Seite 8 bzw. 16 Basispunkte plus historisches Funding. Nur bei BTC-Veränderung unter −2 % über die letzten 168 Stunden zum Einstieg gelten die Varianten. Bei allen übrigen 1.193 Trades bleibt das Ergebnis konstruktionsbedingt gleich. Keine Ersatztrades und keine Umverteilung freier Mittel.

- hard lässt Ausbrüche mit weniger als 0,5 ATR Abstand des Signalschlusses zum vorherigen 55-Kerzen-Extrem aus. half halbiert dort den Einsatz. volume verlangt mindestens das Medianvolumen. wait verwendet die vierstündige Bestätigung aus Guide110 mit unverändertem Ausstiegsplan. −1 ist Short, 1 Long.
- hard verbessert die Gesamtsumme von 219,89 auf 296,82 R. In Abwärtsphasen fallen 450 von 797 Trades weg, davon 128 Gewinner und 108 frühe Stopps innerhalb von 24 Stunden. Die Stoppquote steigt von 25,5 auf 27,4 %. 2026 sinkt der Gewinn dort von 52,31 auf 38,56 R. Bei doppelten Kosten bleiben in Abwärtsphasen −12,50 R.
- Wochen zählen positive bzw. negative Änderungen nach UTC-Einstiegswoche ab Montag. Die letzte Spalte entfernt die größte positive Wochenänderung. exTop10 entfernt die zehn höchsten Einzelergebnisse der jeweiligen Gruppe.

### Nachträgliche Kontrolle zur Handelszahl

Pro Woche und Richtung ziehen wir ohne Zurücklegen genauso viele der ursprünglichen BTC-Abwärtstrades wie hard behält. Die Anzahl ist rückblickend bekannt. Das ist eine Kontrolle der Auswahl innerhalb dieser Gruppen und keine handelbare Strategie. Die nach Jahren getrennten Läufe teilen Jahreswechselwochen anders auf.

[control.txt](control.txt) enthält Jahr, Anzahl, Filterergebnis, exakten Zufallserwartungswert, Differenz und zentrale 95 % aus 2.000 Zufallsauswahlen. Bei gleicher zeitlicher und direktionaler Belegung ergeben sich im Mittel −12,90 R. Der Filter liegt mit −0,37 R innerhalb der Streuung von −44,23 bis +18,16 R. Der zusätzliche Vorteil von 12,53 R ist unsicher. Die beobachtete Gesamtverbesserung von 76,93 R umfasst auch die geringere und anders verteilte Exposition. Keine Freigabe.

## LF31–45

[Guide50](../guide50/LF.md), ausschließlich 35 Monatserste. Von 503 Stunden mit Nachzüglern entfallen 185 auf Cluster mit OI-Rückgang. Cluster erfordern Meldungen in drei verschiedenen Sekunden binnen 60 Sekunden. „einzeln“ umfasst alle übrigen Nichtcluster, „Rest“ gleiches oder steigendes OI von Minute 05 bis 15. Seite 0 fasst beide Impulse zusammen. Verzögerte Reaktion bis Minute 15, simulierter Handel Minute 20 bis 55. Alle19 nutzt dieselben Termine. Tag gewichtet Tage gleich, exBesttag entfernt den höchsten Tagesmittelwert. 11 bzw. 22 bp je Seite.

Die 185 Körbe erzielen brutto +4,95 bp, netto −17,06 bp und in Gegenrichtung −26,95 bp. Keine der 15 Gruppen deckt die Basiskosten. Die Meldungen bilden Liquidationen unvollständig ab.

## PF31–45

[Guide110](../guide110/PF110.md), Januar bis November 2026. Eigenständiges Portfolio mit den bisherigen Signalen, ohne GT-Filter. 1.000 USDT Start, maximal 30 USDT Gesamtnominal, inverse historische Risikogewichte, keine Wiederanlage. Bei negativem letztem abgerechneten Zeitblock oder paralleler Belegung halbiert die jeweilige Variante den neuen Einsatz. Bei beiden Bedingungen zusammen bleibt ein Viertel. Gleichzeitige Ausstiege gelten erst nach dem Einstieg als bekannt. Die Parallelbelegung ist ein Ersatzmaß für gemeinsames Risiko, keine Schätzung von Korrelationen.

Bei drei Plätzen sinkt der maximale Rückgang auf abgerechneter Basis durch Halbierung bei Parallelbelegung von 0,795 auf 0,418 %, der Endstand von 1.005,33 auf 1.003,66 USDT. Intraperiodische Verluste sind nicht erfasst. Ohne die drei besten Körbe liegen bei 22 bp alle Varianten unter Startkapital. PF43–45 zeigen Differenzen zu PF39, DD in Prozentpunkten. Keine Aktivierung.

## Reproduktion

Python 3.12 aus diesem Ordner, Standardbibliothek. Daten und Module aus guide20, guide50 und guide110 am Stand e04838a825c2beebbc50827dc763405553049806. Gegenprüfungen unter #3639 und #3640.

```sh
python -m unittest -v
python study.py > Ergebnisse.md
python control.py > control.txt
```
