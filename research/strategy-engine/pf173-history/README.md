# Guide · Wie viel Vorgeschichte hat PF173?

[Vorabplan #3973](https://github.com/Achi1984/meridian/issues/3973) · [Datenstand](https://github.com/Achi1984/meridian/tree/f7c168e7d8b8d186d8ccb43f667399bca86d8b14/research) · [Vergleich #3952](https://github.com/Achi1984/meridian/pull/3952)

**PF173 startet sechsmal kalt.** Die gemeinsame Wiedergabe der drei Teile je Fenster entspricht exakt drei getrennten Starts. Bei PF184 fallen drei der fünf kostenbedingten Größenänderungen in die ersten 30 Tage ab 03.08.2023. Für diesen Start fehlt eine frühere Vergleichsreihe. Bei PF182 liegen alle 35 Größenänderungen außerhalb der Startphase. Spätere indirekte Folgen eines anderen Anfangszustands bleiben möglich.

| Segment | Signale mit kurzem Vorlauf / alle | Ausführungen mit kurzem Vorlauf / alle bei 1× | Davon mit Ausstieg im anderen Fenster | Größenänderungen bei kurzem Vorlauf |
|---|---:|---:|---:|---:|
| Jan–Nov 2024 | 15/190 | 10/137 | 9 | 0 |
| Jan–Nov 2025 | 26/284 | 18/177 | 18 | 0 |
| Jan–Nov 2026 | 15/245 | 11/152 | 11 | 0 |
| Aug–Dez 2023 ab 03.08. | 42/143 | 24/103 | 0 | 3 |
| Dez 2024 | 29/31 | 23/25 | 23 | 0 |
| Dez 2025 | 32/33 | 18/19 | 16 | 0 |

Das Ranking verwendet das realisierte Netto der vorigen 30 abgeschlossenen UTC-Tage, 5 bp passiv, 11 bp aktiv und 11 bp am Ausstieg, Funding unverändert. Bei 3× steigen die Gesamtzahlen von 466 auf 467 und von 147 auf 149. Die Anzahlen mit kurzem Vorlauf bleiben bei 39 und 65. Im August 2023 wird dabei ein früher Einstieg durch einen anderen ersetzt. Pfade nicht summieren.

Ein kurzer Vorlauf bedeutet, dass mindestens ein Kalendertag der Rückschau vor dem jeweiligen Segmentbeginn liegt. Bei 38 von 39 bzw. 39 von 65 frühen Ausführungen lag mindestens ein abgeschlossener Modelltrade des anderen Fensters in genau diesen fehlenden Tagen. Diese Trades stammen aus einem getrennten Portfolio. Sie dienen nur als Zeitbeleg. Das Ergebnis belegt weder fehlende Rohkurse noch einen bestimmten Einfluss auf Gewinn oder Drawdown. Die Prüfung deckt keine Lücken innerhalb der Segmente ab.

Eine Datenprüfung, keine weitere Handelsvariante. Die dokumentierten Einzelstarts bleiben gültig. Für Aussagen über fortlaufende Gewichtung fehlen durchgängige Signale und ein konsistenter Anfangsbestand. Vor einem neuen Vergleich durchgehenden Vorlauf und unveränderte Methode registrieren. Keine Freigabe.

## Reproduktion

Python 3.10+ im vorliegenden Ordner des vollständigen Repositorys, ohne Netz oder Zusatzpakete.

```sh
python3 -m unittest -v
python3 history.py | cmp - result.json
```

Sechs Quelldateien per SHA-256 fixiert. Der Import prüft alle 926 mix-Schlüssel aus den CSVs gegen Guide810, gruppiert nach Quelle, Symbol, Seite und Jahr. Guide760 liefert keine mix-Zeilen. Die SQL-Gegenrechnung erzeugt für jedes Signal 30 einzelne Kalendertage und prüft die Anzahl fehlender Tage und fremder Ausstiege gegen die UTC-Intervallrechnung. Die Ausführungen selbst stammen unverändert aus Guide810. Keine neue PnL-Rechnung oder unabhängige Marktstichprobe.
