# Braucht die engere Gewinnsicherung einen zweiten Schlusskurs?

**Entscheidung: keine Aktivierung.** Der kleine Vorteil gegenüber der durchgehenden 5-%-Schwelle entsteht ausschließlich im künstlichen Umkehrverlauf. Gegenüber der sofortigen Verengung wird die mittlere Differenz negativ, wenn der Erholungsverlauf fehlt. Die Beispiele prüfen nur die Mechanik. Sie sind keine unabhängigen Marktbeobachtungen.

[Vorab festgelegter Test #3158](https://github.com/Achi1984/meridian/issues/3158) auf [#3121](https://github.com/Achi1984/meridian/pull/3121), Stand 11e656e8. Die vorhandenen sechs Preiswege und sechs Indexwege bleiben unverändert. Jede Kombination startet mit 1.000 Recheneinheiten. Kein Abruf von Betriebsdaten oder Testfenstern.

## Ausstieg

Nach einem Hoch von mindestens 110 bei Einstieg 100 und einem abwärts gerichteten Index gilt dauerhaft die engere Schwelle. Der [Index](PHASE.md) ist eine Periode verzögert. Erst zwei aufeinanderfolgende Schlusskurse mindestens 2 % unter dem jeweiligen Hoch lösen den engen Ausstieg aus. Eine Erholung über die Schwelle hebt die erste Unterschreitung auf. Die breite Schwelle bei 5 % Rückgang gilt immer sofort. Ausführung zur nächsten Eröffnung inklusive der vorgegebenen Sprünge, spätestens zur neunten Eröffnung.

## Vollständiger Vergleich

| Kosten pro Seite | Netto mit Bestätigung | Sofort eng | Durchgehend 5 % |
|---|---:|---:|---:|
| 25 Basispunkte | 52,50 | 47,53 | 51,40 |
| 50 Basispunkte | 47,25 | 42,30 | 46,15 |

Jeweils Mittel über 36 Kombinationen. Die letzte Spalte der folgenden Tabelle zeigt die Spannweite der mittleren Differenz, wenn jeweils einer der sechs Preiswege mit allen seinen Indexvarianten entfällt.

| Kosten | Referenz | Besser / gleich / schlechter | Differenz | Schlechtester Fall | Ohne je einen Preisweg |
|---|---|---:|---:|---:|---:|
| 25 bp | Sofort eng | 4 / 29 / 3 | +4,98 | −19,90 | −0,66 bis +7,96 |
| 25 bp | Durchgehend 5 % | 2 / 34 / 0 | +1,11 | 0,00 | 0,00 bis +1,33 |
| 50 bp | Sofort eng | 4 / 29 / 3 | +4,95 | −19,80 | −0,66 bis +7,92 |
| 50 bp | Durchgehend 5 % | 2 / 34 / 0 | +1,10 | 0,00 | 0,00 bis +1,32 |

Bei der Erholung verkauft die Bestätigung in zwei Fällen zu 122 statt 112. Bei der Umkehr kostet das Warten in drei Kombinationen jeweils zwei Kurspunkte gegenüber dem sofort engen Ausstieg. Im Sprungbeispiel steigt die Ausführung von 90 auf 92. Der weite Stopp garantiert bei einer Kurslücke keinen bestimmten Ausführungspreis.

## Reproduktion

Im selben Ordner mit Python 3.10 oder höher ausführen.

```sh
python3 -B -m unittest -q
python3 -B confirmation.py
```

19 Tests einschließlich der beiden Vorgängermodule. Eine separate Rechnung aus den festgelegten Preis- und Indexfolgen bestätigte alle Tabellenwerte. Keine nachträgliche Anpassung und keine Änderung einer Handelsregel im Betrieb.
