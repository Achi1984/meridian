# Guide210 · Hält der Marktphasenfilter auf weiteren Märkten?

**Keine Freigabe.** Die Filterregel erhöht das historische Ergebnis auf zehn zusätzlichen Märkten um 35,19 R. In den früheren Jahren kostet sie 9,53 R. Bei gleicher Handelszahl je Woche und Richtung liegt sie 10,10 R unter der zufälligen Auswahl. Der Vorteil der Auswahl innerhalb der jeweiligen Woche hat sich damit nicht bestätigt.

[Prüfplan vor Datenabruf](PLAN.md) · [50 Einzelprüfungen](Ergebnisse.md) · [Abdeckung](coverage.json) · [Datenlauf](https://github.com/Achi1984/meridian/actions/runs/53183398071)

## GT71–90 · Vorab festgelegter Transfer

Binance USD-M, Januar 2022 bis November 2026. AAVE, COMP, DASH, ETC, FIL, SUSHI, UNI, XLM, XTZ und ZEC gehören nicht zum ursprünglichen Guide20. Gleiche Kalenderzeiten und gemeinsame Bewegung mit BTC begrenzen die Unabhängigkeit. Die Auswahl ist rückblickend und lässt Überlebensverzerrung zu. Vier Reihen 2022 (FIL, SUSHI, XLM, ZEC) scheitern an der Prüfung auf fehlende oder doppelte Intervalle. XTZ 2025 und 2026 verletzt die Fundingvorgabe des bestehenden Replays. 44 von 50 Marktjahren verwendbar. Keine Ersetzung.

Unverändertes [Vierstundenmodell](../guide-3586/replay.py) mit Neustart und Schlussbewertung je Kalenderjahr, historischem Funding, 8 bzw. 16 Basispunkten je Seite. 1 R ist Stopdistanz plus geplante Kosten. Der Filter entfernt nur ursprüngliche Signale mit BTC-Rückgang über 2 % in den letzten 168 abgeschlossenen Stunden und Ausbruchsabstand unter 0,5 ATR. Keine neue Signalgenerierung während ausgelassener Trades. Δ und Δ2× zeigen Filter minus Basis bei normalen und doppelten Kosten. Die Summe paralleler Einzeltrades ist keine Kontorendite.

- 1.449 Trades, davon 499 in BTC-Abwärtsphasen. Dort bleiben 249 mit +28,53 R statt −6,67 R insgesamt. Der Filter verbessert acht von zehn Einzelmärkten. Allein XLM trägt 129,34 R zum gefilterten Gesamtergebnis von 201,59 R bei.
- ΔZufall vergleicht nur BTC-Abwärtsphasen. Erwartungswert je ISO-Woche und Richtung gleich Gruppenmittel mal Anzahl behaltener Trades. Die Vergleichszahl steht erst rückblickend fest. Zufall ergibt +38,63 R. Dieselbe Kontrolle ergab auf den Entwicklungsdaten einen Vorsprung des Filters von 12,53 R. Die wöchentliche Belegung selbst wird damit nicht getestet.
- 5.000 Ziehungen ganzer UTC-Einstiegswochen mit Zurücklegen inklusive leerer Wochen ergeben für Δ einen zentralen Bereich von −20,02 bis +87,25 R. Das erhält Gleichzeitigkeit innerhalb von Wochen, ignoriert längere Abhängigkeiten und liefert keine Garantie. Zeitfenster und Märkte überschneiden sich in den 50 Prüfzeilen. Keine Auswahl neuer Schwellen aus diesen Ergebnissen.

## LF46–60 · Zeitversetzte Altcoin-Reaktion

95 gemeinsame Fenster an 31 der 35 untersuchten Monatsersten aus [Guide50](../guide50/LF.md). BTC-Liquidationscluster mit OI-Rückgang und mindestens einem Nachzügler. Gerade UTC-Startstunden, Einstieg Minute 20, Ausstieg Minute 55 oder Folgestunde Minute 55. Keine reguläre 8h-Fundinggrenze dazwischen. Identische gleichgewichtete Körbe. Die Felder short und long in events.csv stehen für kurze und lange Haltedauer, beide in Impulsrichtung. ΔTag gewichtet UTC-Tage gleich. Größe nach gemeldetem Nominal der dominanten Seite in den ersten 15 Minuten, keine vollständige Erfassung aller Liquidationen.

Bei 11 bp je Seite verschlechtert die Verlängerung den Mittelwert von −17,30 auf −27,04 bp. Auch bei hypothetischen 5 bp bleibt der Mittelwert negativ. Keine Maker-Fills unterstellt oder nachgewiesen. Sechs große Ereignisse an fünf Tagen reichen für keine belastbare Teilgruppenbewertung.

## PF46–60 · Tatsächliche Korrelationen der Transfermärkte

Drei Plätze mit je einer Risikoeinheit. Bei gleichzeitigem Signal alphabetische Reihenfolge, Freigabe am Ende der Ausstiegskerze. Basis ohne Filter, Filter mit unveränderter Größe, parallel halbiert mit Filter bei jeder Überlappung. rho halbiert mit Filter ab 0,6 gerichteter Pearson-Korrelation zu mindestens einer offenen Position, rhoBasis ebenso ohne Filter. 180 vor Einstieg abgeschlossene Vierstundenrenditen, multipliziert mit den Positionsrichtungen. Nach Jahreswechsel fehlt anfangs Historie, dann ebenfalls Halbierung. Lücke und hoch zählen betroffene Einstiege. Kein Nachfüllen reduzierter Risiken.

Unter den gefilterten Varianten sinkt der maximale Rückgang auf Basis abgerechneter Ergebnisse von 48,08 R auf 33,85 R durch die Korrelationsregel. Pauschale Halbierung bei Überlappung erreicht 31,98 R bei geringerer Gesamtexposition. Für 2024 bis November 2026 sind alle fünf Varianten bei doppelten Kosten negativ. Unterschiedliche Einsätze, Reihenfolge und freie Plätze beeinflussen das Ergebnis. Offene Verluste und tatsächliche Ausführbarkeit sind nicht erfasst. Kein Vergleich mit dem früheren USDT-Mischportfolio.

## Reproduktion mit Python 3.12 im Forschungsordner

```sh
python -m unittest -v
python study.py > Ergebnisse.md
```

Für den Neuaufbau mit öffentlichen Daten zuerst die acht unit-Dateien nach Guide50 erzeugen und hier ablegen. Dann collect.py mit Argument 0 bis 5 getrennt aufrufen, Standardausgabe jeweils in part0 bis part5 speichern und python prepare.py ausführen. Die fünf Tage in days.txt ergänzen fehlende Folgekurse bei neutralen Folgestunden. Die Archivprüfsummen werden gegen Guide50 abgeglichen. Die generierte coverage.json mit dem gespeicherten Stand vergleichen, bei Abweichungen die Quelle prüfen.

Optionale unabhängige Gegenrechnung mit python cross.py nach Neuaufbau in einer Arbeitskopie. Aus [Claude #3651](https://github.com/Achi1984/meridian/actions/runs/53183222886) rho.py als rho_ref.py und aus [Copilot #3653](https://github.com/Achi1984/meridian/blob/f7eb5db433ffbeccf80d7a9fcf5b652d4798ffb4/research/guide210-copilot/control_ref.py) control_ref.py bereitstellen. Alle 4.547 Paarprüfungen einschließlich 256 fehlender Werte und die Kontrollsumme für 499 Trades stimmen überein. Das prüft die beiden Rechenverfahren, keine vollständige unabhängige Wiederholung.
