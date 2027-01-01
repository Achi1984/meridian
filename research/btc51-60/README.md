# BTC51–60 · Liefert der BTC-Orderflow zusätzliche Information für ALGO?

[Vorabregeln #3541](https://github.com/Achi1984/meridian/issues/3541) · [Hypothese BTC50](../btc41-50/README.md) · [Datenvertrag QT221–240](https://github.com/Achi1984/meridian/issues/3540)

**Forschungsstand** · Die Auswertung wurde ausschließlich mit künstlichen Daten geprüft. Marktbeobachtungen und Aussagen zur Prognosegüte stehen aus. Dieses Verzeichnis startet weder eine Datenerfassung noch Orders.

## BTC51–52 · Ziel und Zeitgrenzen

| UTC-Zeitfenster | Zweck | Geplante Minuten |
|---|---|---:|
| 3. Januar 2027 bis vor 2. Februar 2027 | einmalige Schätzung | 43.200 |
| 2. Februar 2027 bis vor 3. April 2027 | eingefrorener Vergleich | 86.400 |

Primärziel ist die ab einer vollen Minute t erzielbare **simulierte Netto-Dezimalrendite** eines ALGO-Kaufs über 1.000 USDT vor Gebühren mit Verkauf derselben Menge eine Minute später. QT221–240 nimmt das erste vollständige Buch nach der gemessenen Latenz, 10 Basispunkte je Seite, OKX Spot ohne Funding. Die Geld-/Briefdifferenz steckt in den Buchpreisen. Kapitalzuteilungen und Kelly-Gewichte verändern diese Zielgröße nicht.

Die Eingangsdaten werden von QT221–240 erzeugt. Eine Zeile je Entscheidungsminute, aufsteigend und eindeutig. Zusätzliche Spalten sind erlaubt.

| CSV-Spalte | Inhalt |
|---|---|
| minute | UTC-Unixzeit in Millisekunden, durch 60.000 teilbar |
| algo_ofi, btc_ofi | Normierter Orderflow der vorigen Minute mit lokal bereits empfangenen Ereignissen |
| algo_net, btc_net | Nettoertrag geteilt durch Nominal, einschließlich beider Gebührenseiten |
| exit_ms | Spätere Abschlusszeit der beiden simulierten Verkäufe in UTC-Millisekunden |
| valid | 1 für beide vollständig beobachteten Geschäfte, sonst 0. Bei 0 dürfen Merkmale und Renditen leer bleiben. |

Die Auswertung prüft Zeitstempel und Vollständigkeit. Ob die Ereignisse tatsächlich rechtzeitig empfangen wurden, hängt vom Quellprotokoll des Sammlers ab.

## BTC53–55 · Lücken und Schätzung

Fehlende Zeilen, als ungültig gemeldete Minuten und Abschlüsse über den Periodenrand werden separat gezählt. Beide Verkäufe müssen vor der jeweiligen Grenze liegen. Ein Verkauf exakt an der Grenze schließt die Zeile aus. Pro UTC-Tag sind mindestens 1.368 gültige Paare erforderlich. Diese Vorgabe gilt auch für die Zeitverschiebung ab dem zweiten Tag. Lücken werden weder interpoliert noch nachträglich durch Renditen von null ersetzt.

Zwei lineare Regressionen mit Konstante nach der Methode der kleinsten Quadrate verwenden je Vergleich dieselben Minuten. Die Basis enthält nur ALGO-Orderflow, das erweiterte Modell zusätzlich BTC-Orderflow. Kein Parameterlauf. Bei unvollständiger Trainingsabdeckung oder fehlender Identifizierbarkeit entsteht kein zulässiges Modell. Koeffizienten und Prüfsummen der verwendeten Trainingszeilen und des Skripts bleiben im Fit-Protokoll festgehalten. Für die Schlussprüfung wird die Anpassung ausschließlich mit den ursprünglichen Trainingsdaten verifiziert. Die Prognosen verwenden die gespeicherten Koeffizienten.

## BTC56–59 · Kontrollen und Unsicherheit

- Gegenrichtung mit BTC als Ziel und BTC-Orderflow als Basis. Der ALGO-Orderflow ist hier das zusätzliche Merkmal.
- Negativkontrolle mit ALGO als Ziel und zusätzlichem BTC-Orderflow exakt 24 Stunden früher. Die Verschiebung nutzt das volle Minutenraster. Fehlt der frühere Wert, entfällt das Paar. Der erste Trainingstag ist hierfür ausgenommen.
- Primärmaß je Minute ist der quadrierte Fehler der Basis abzüglich des quadrierten Fehlers des erweiterten Modells. Positive Mittelwerte sprechen für geringere Fehler mit BTC.
- Für das 95-%-Intervall werden 10.000-mal je 60 vollständige UTC-Tagesblöcke mit Zurücklegen gezogen, Startwert 3526. Beide Fehler bleiben gepaart. Pro Ziehung wird durch die Zahl der enthaltenen Beobachtungen geteilt. Die Grenzen sind die empirischen Quantile bei 2,5 und 97,5 %. Abhängigkeiten über Tagesgrenzen können bestehen bleiben.
- Bei einer Intervallgrenze von null oder Einschluss der null bleibt der Vergleich offen. Verbessert auch die Negativkontrolle den Fehler eindeutig, wird ein positives Primärergebnis als unentschieden ausgewiesen. Die Gegenrichtung wird separat berichtet. Die drei Vergleiche sind keine unabhängigen Handelsnachweise.

## BTC60 · Ablauf

Python 3.11 oder neuer mit pandas und NumPy. Aus research/btc51-60 ausführen. Die acht Tests nutzen temporäre künstliche Daten, einschließlich eines vollständigen 90-Tage-Durchlaufs mit simulierten Zeitgrenzen.

```sh
python -m unittest test_validate60
```

Am 2. Februar UTC nach Abschluss des Trainings einmalig das Protokoll erzeugen und unveränderlich separat sichern. Der Fit liest nur Zeilen vor dem Testbeginn. Die Datei darf noch nicht existieren.

```sh
python validate60.py fit minutes.csv fit.json
```

Ab 3. April UTC über alle 90 Tage prüfen. Vorher ist der Abschluss gesperrt. Ein bestehender Ergebnisordner wird nicht überschrieben.

```sh
python validate60.py final minutes.csv fit.json final-report
```

coverage.csv enthält die Tagesabdeckung, result.json das Urteil, die Fehler, Intervalle und Prüfsummen. Eine fehlende Registrierung, verspätete Erfassung oder fehlende Tage erfordern einen getrennt vorab festgelegten Durchlauf. Die lokalen Zeit- und Dateiprüfungen ersetzen kein extern datiertes Register. Auch eine geringere Fehlervarianz allein rechtfertigt keine Handelsfreigabe.
