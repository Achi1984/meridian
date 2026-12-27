# ECO04 · Statistische Verfahren am künstlichen Beispiel

**Gesperrt.** Rechenprobe ohne Markt-, Konto- oder Strategiedaten. Keine Änderung an M19.183, Stichprobenplan, Bonferroni-Grenze oder Beobachtungssperre. Die früheren Nachweise und die Zahl der Versuche bleiben unberührt.

Im Verzeichnis mit Python 3 und Standardbibliothek ausführen.

```sh
python3 -B stats_demo.py
python3 -B -m unittest -q test_stats_demo
```

Der Aufruf akzeptiert keine Argumente. 216 künstliche Zeilen mit gemeinsamem autoregressivem Rauschen und individuellen Störungen, drei vorgegebene Verschiebungen 0, −0,8 und +0,45. Startwert des gemeinsamen Prozesses null. Zufallsstartwerte 41005 für das Beispiel und 41006 für 1.999 gemeinsame Ziehungen. Die Beispieleinstellungen gelten ausschließlich für die Softwareprüfung.

| Verfahren | Gegenstand | Ergebnis des Beispiels |
|---|---|---|
| Stationärer Blockbootstrap | Für alle Spalten dieselben Zeitindizes. Gleichverteilte Neustarts mit Wahrscheinlichkeit 1/6, sonst zirkulär weiter. | Geschätzte Standardfehler der Mittelwerte 0,072982 / 0,064333 / 0,075505 |
| Hansen SPA | Globaler einseitiger Test. Größter standardisierter Mittelwert, mindestens null. | Beispiel-p = 0,0005 |
| Romano–Wolf | Einseitige unstudentisierte Basisform auf derselben Skala. Zentrierte Maxima der jeweils verbleibenden Familie und kumulatives Maximum der Teil-p-Werte. | Angepasste Beispiel-p in Originalreihenfolge 0,117 / 1 / 0,0005 |

SPA verwendet Hansens analytische Varianz des stationären Bootstrap für den mit √n skalierten Mittelwert. Derselbe Nenner gilt für Original und Replikate. Bei t unter −√(2 log log n) bleibt der negative Mittelwert bestehen, sonst wird auf null zentriert. Die Berechnung verwendet in beiden Tests (1 + Anzahl mindestens gleicher Statistiken) / (B + 1). Dies ist eine konservativere Zählkonvention gegenüber Hansens striktem Vergleich ohne Zuschlag. Sie erzeugt keinen exakten Test für kleine Stichproben.

Die sieben Tests umfassen die vollständige Aufzählung aller Pfade für n = 3 zum Varianzvergleich, zirkuläre Fortsetzung, Koppelung der Spalten, ungültige Varianzen, SPA-Schwelle, Rangbindungen und Reproduzierbarkeit. Es wurde keine Fehlerquote über viele simulierte Nullwelten kalibriert.

**Auslegungsgrenze.** Der kleinste darstellbare Beispielwert 0,0005 liegt bereits über 0,05/178. Selbst die künstliche positive Kontrolle kann die Meridian-Hürde damit nicht prüfen. Eine künftige Anwendung erfordert unter anderem vollständige Familien, vorab festgelegte Verlustdifferenzen, ausreichend viele Ziehungen und begründete Annahmen zu Stationarität und Abhängigkeit. Die unstudentisierte Basisform kann bei unterschiedlichen Streuungen wenig trennscharf sein. Ein globaler SPA-Befund identifiziert keinen einzelnen Gewinner.

## Originalarbeiten

- [Politis und Romano 1994, The Stationary Bootstrap](https://doi.org/10.1080/01621459.1994.10476870)
- [Hansen 2005, A Test for Superior Predictive Ability, S. 371–372](https://doi.org/10.1198/073500105000000063)
- [Romano und Wolf 2005, Stepwise Multiple Testing as Formalized Data Snooping](https://www.ssc.wisc.edu/~bhansen/718/RomanoWolf2005.pdf)
- [Romano und Wolf 2016, Berechnung der angepassten p-Werte, Abschnitt 3](https://www.econstor.eu/bitstream/10419/162422/1/econwp219.pdf)
