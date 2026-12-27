# M20.161–180 · Was erklärt den Rückgang der Rotation?

**Die Gewinner wurden kleiner. Die Trefferquote blieb ähnlich.** Auf 100 USDT je Einstieg entfielen 2026 bei verdoppelten Kosten nur noch 0,016 USDT Nettoergebnis pro Trade. Der Rückgang ist beobachtbar. Für einen dauerhaften Verlust des Handelsvorteils reicht die Datenlage nicht. Keine Umschichtung und keine Aktivierung.

[Prüfplan #2960](https://github.com/Achi1984/meridian/issues/2960) auf [M20.141–160](../m20141/README.md). Datenende 30.11.2026 UTC. 2027 bleibt gesperrt. Keine nachträgliche Auswahl von Parametern.

## 161–165 · Handelsfrequenz und Ergebnis je Trade

Ursprüngliche OKX-Longs ohne ALGO. Jeweils 303 Kalendertage für Einstiege von Februar bis November ohne 29. Februar. Es zählen nur im Archiv geschlossene Positionen. Die Werte sind Modellrechnungen einschließlich Funding bei 14 Basispunkten je Seite. Eine Summe über Einstiege mit je 100 USDT ist keine Kontorendite.

| Jahr | Trades | Treffer | Ø Gewinner | Ø Verlierer | Ø netto | Summe netto |
|---|---:|---:|---:|---:|---:|---:|
| 2024 | 77 | 59,74 % | 5,07 | −3,91 | 1,458 | 112,24 |
| 2025 | 41 | 58,54 % | 3,66 | −3,44 | 0,712 | 29,20 |
| 2026 | 32 | 59,38 % | 1,60 | −2,31 | 0,016 | 0,50 |

[Monatsdaten](months162.csv) enthalten auch Monate ohne Einstieg. Im Jahr 2026 standen 9,75 USDT Bruttoertrag 8,97 USDT modellierten Ausführungskosten und 0,28 USDT Fundingaufwand gegenüber. Positives Funding in der CSV ist eine Gutschrift. Bei 7 Basispunkten blieben 4,99 USDT netto.

Die Summe sank von 2024 auf 2026 um 111,74 USDT. Davon entfallen rechnerisch 33,15 auf weniger Einstiege und 78,59 auf den niedrigeren Mittelwert. Die symmetrische Zerlegung multipliziert die Änderung der Anzahl mit dem Durchschnitt beider Jahresmittel und die Änderung des Jahresmittels mit der durchschnittlichen Anzahl. Sie beschreibt Beiträge zur Differenz ohne Kausalaussage.

[Getrennte Gewichtungskontrollen](matched163.csv) nutzen alle 150 Einstiege. Bei gleichen Gewichten je Coin sank das mittlere Netto von 1,79 über 0,23 auf 0,17 USDT. Bei gleichen Gewichten für die beiden BTC-Phasen sank es von 0,82 über 0,21 auf 0,016 USDT. Maßstab ist der letzte abgeschlossene UTC-Tageskurs gegenüber seinem 200-Tage-Mittel. Die beiden Kontrollen standardisieren jeweils nur einen Faktor. Einzelne Coin-Gruppen haben nur drei Beobachtungen.

## 166–170 · Bewegung während der Haltedauer

[Beide Kostenstufen und alle Kennzahlen](annual161.csv). Jede Position bleibt 24 Stunden offen. Für jede Viertelstunde nach Einstieg berechnen wir den hypothetischen Verkaufserlös abzüglich Einstiegskapital, beider Kosten und bis dahin angefallenem Funding.

| Jahr | Ø höchstes Netto | Median höchstes Netto | Median bis zum Hoch | Median längste positive Serie |
|---|---:|---:|---:|---:|
| 2024 | 5,02 | 2,98 | 12 h 30 min | 9 h |
| 2025 | 4,08 | 3,18 | 9 h 15 min | 10 h |
| 2026 | 1,99 | 1,15 | 12 h 45 min | 7 h 52,5 min |

Das erste beobachtete Maximum ist erst rückblickend bekannt. Es dient ausschließlich der Beschreibung. Die längste Folge positiver Rasterwerte mal 15 Minuten schätzt die Zeit im Gewinn. Sie misst keinen ununterbrochenen Markttrend zwischen den Beobachtungen. Die Höhe der Bewegung sank deutlicher als die Dauer. Ein generell früheres Hoch ist nicht zu erkennen.

## 171–175 · Getrennte Konten

[Kapitalvergleich](capital171.md) mit 1.000 USDT über beide vollständigen Entwicklungsfenster. Eine Verschiebung von 50 auf 60 % Rotation zulasten von ALGO erhöhte den maximalen Rückgang in allen vier Fällen. Die Simulation skaliert vorhandene Positionen linear. Die frühe Bewertung enthält eine Datenlücke.

## 176–180 · Wie stabil ist der Befund?

[Änderungen gegenüber 2024](change176.csv) in USDT je 100 USDT Nominal. Für jeden der 10.000 Durchgänge werden zehn Kalendermonate mit Zurücklegen gezogen. Dieselben Monate gelten für alle Jahre und Kostenstufen. Alle Trades eines gezogenen Monats bleiben zusammen. Leere Monate tragen weder Gewinn noch Trades bei. Alle Durchgänge hatten auf beiden Seiten mindestens einen Trade. Startwert 20161, linear interpolierte 2,5- und 97,5-Perzentile.

| Vergleich bei 14 bp | Änderung je Trade | 95-%-Intervall |
|---|---:|---:|
| 2025 gegenüber 2024 | −0,75 | −2,62 bis +1,31 |
| 2026 gegenüber 2024 | −1,44 | −3,79 bis +0,73 |

Auch bei 7 bp schließen beide Intervalle null ein. Es gibt nur zehn Monatsblöcke pro Jahr. Abhängigkeiten über Monatsgrenzen und die Nutzung bekannter Entwicklungsdaten begrenzen die Aussagekraft.

[Einzelauslassungen](omit178.csv) zeigen den Einfluss des Novembers. Allein im November 2024 entstanden 75,10 USDT der 112,24 USDT. Ohne November dreht sich die Differenz 2025 auf +0,09 USDT je Trade. 2026 bleibt sie bei −0,25 USDT. Auch ohne DOGE dreht sich 2025 das Vorzeichen. 2026 bleibt der Abstand nach jeder einzelnen Auslassung negativ. Die Zusatzkontrolle ohne den letzten November-Einstiegstag aller Jahre berücksichtigt die unvollständige Beobachtung am Datenende. Die Differenz 2026 beträgt dann −1,41 USDT je Trade.

Die Vorabregel verlangt für beide Folgejahre und Kostenstufen eine negative obere Intervallgrenze und ausschließlich negative Einzelauslassungen. Diese Bedingungen sind nicht erfüllt. Die Auslassungen begründen weder einen Monatsfilter noch eine Coin-Auswahl.

## Nachrechnung

Python 3.11 im Modulordner. Absolute Umgebungsvariablen setzen. OLD enthält die ursprünglichen M19-Module, DATA die historischen Archive, INPUT und BTC die input.json und btc.csv aus #2934, PREV die temporären fixed-Handelslisten aus #2949. Die Kontrollrechnungen verwenden dieselben Marktdaten.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```

[Claude #2961](https://github.com/Achi1984/meridian/actions/runs/52100636801) prüft 150 Kursverläufe bei beiden Kostenstufen. [Copilot #2963](https://github.com/Achi1984/meridian/pull/2963) prüft die vier Beitragszerlegungen. verify161.py berechnet die 28.800 Viertelstundenwerte aus Kursen, Kosten und Funding erneut und kontrolliert die Intervallgrenzen durch erneutes Ziehen der Monatsblöcke mit identischem Startwert.
