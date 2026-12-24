# Meridian 14 · Betrieb und Handelsqualität

24.12.2026 · [Vorabplan #2405](https://github.com/Achi1984/meridian/issues/2405) · [Claude #2406](https://github.com/Achi1984/meridian/issues/2406) · [Ausgangsmodell](../m13/ok100/README.md)

**Entscheidung** — Kein neuer Handelslauf. Die beiden Zusatzsignale scheitern im Kostenstress. Die bestehende Referenz bleibt unverändert. Kein Eingriff in Konten, Zeitpläne oder Vorwärtstests. 2027 ist gesperrt.

## M14.01 · Betriebsprüfung

[Prüfverfahren](NOTES.md) für die privaten Inventare vom 23. und 24.12. Der Abgleich umfasst die 19 GitHub-Quellen des bisherigen Exports und getrennt davon die Demoagenten. Zusätzlich wurden die einzelnen Zustandsdateien der 20 Paper- und fünf Vorwärtstestzeilen der Hauptgruppe gelesen. Aktuelle Kontodaten und Agentenprotokolle verbleiben außerhalb des Forschungszweigs. Die Prüfung deckt keine externen privaten Serverprozesse ab.

## M14.02 · Liquidität

Der [einmalige Abruf](https://github.com/Achi1984/meridian/actions/runs/51594961206) aktueller Instrumentendaten scheiterte auf dem GitHub-Runner vor dem Buchabruf. Binance antwortete mit HTTP 451, OKX mit 403. Damit gibt es keine verifizierte aktuelle Ausführbarkeit für 25 USDT. Das Programm book14.py simuliert beide Seiten am jeweils besten Kurs mit abgerundeter Menge und bis zu 20 Stufen. Aktuelle Regeln werden nie rückwirkend auf ältere Trades angewandt.

Der [historische Archivlauf](https://github.com/Achi1984/meridian/actions/runs/51595148250) prüft getrennt davon die **ursprünglichen M13-Einstiege mit ihren damaligen Modellmengen**. Er setzt keinen Ausführungspreis für die späteren M14-Zusatzsignale. Nur Beobachtungen strikt vor dem Einstieg und höchstens fünf Minuten alt sind zulässig.

- OKX bietet 37 von 40 vollständigen Büchern. Die Menge war auf beiden Seiten innerhalb von 20 Preisstufen darstellbar. Der Verkauf benötigte höchstens zwei Stufen. Medianer Spread 2,31 Basispunkte, medianes Alter 37 Millisekunden. Drei Fälle bleiben offen.
- Bei Binance passten 107 von 118 Verkäufen in die aufsummierte Geldseite innerhalb von 1 % Abstand. Medianes Alter 28 Sekunden. Elf fehlende oder alte Beobachtungen. Ein genauer Ausführungskurs lässt sich aus dieser Summe nicht rekonstruieren.

[Einzelprüfung](depth.csv) mit Zeitabstand und Markttiefe. Die Dateien archive0 bis archive7 enthalten die extrahierten historischen Daten und, soweit verfügbar, Prüfsummen. Eine im Buch sichtbare Menge garantiert keine Ausführung.

## M14.03 und M14.04 · Historische Diagnose

158 bereits untersuchte D7-Einstiegszeitpunkte des eingefrorenen M13-Mixes bis 30.11.2026 UTC. Beide Regeln werden einzeln mit je 25 USDT Zielnominal auf den ursprünglichen Preisverläufen simuliert. Keine Umschichtung und keine Annahme eines gemeinsamen Zusatzkontos. Mengenraster sind Schätzungen aus M13.85, Mindestwert im Szenario 5 USDT. Minutenöffnungen bestimmen die Signale, Ausführung eine Minute später. Die 10-%-Verlustschwelle wird ebenfalls auf Minutenöffnungen gemessen. Der Ausstieg folgt am nächsten Open, spätestens 120 Stunden nach dem ursprünglichen D7-Einstieg. Kurslücken und zwischenzeitliche Ausschläge bleiben ein Risiko. Funding nach Einstieg bis einschließlich Ausstieg mit dem jeweiligen Vorzeichen, OKX mit den bisherigen Markpreisnäherungen.

- **Short-Wiedereinstieg** setzt einen modellierten Stopp des ursprünglichen Shorts voraus. Die erste Minutenöffnung ab dem Stopp bei höchstens 105 % des D7-Einstiegskurses löst innerhalb der ersten 24 Stunden einen erneuten Short aus.
- **Long** nutzt die erste Minutenöffnung ab Minute 1 bei mindestens 105 % des D7-Einstiegskurses innerhalb der ersten 24 Stunden. Auch die späteren Verlierer und Verläufe ohne Signal sind im Ausgangsbestand enthalten.

[Netto in USDT](results.csv) mit 10 Basispunkten je Seite. Stress mit 20 Basispunkten je Seite und zusätzlich ohne die fünf besten positiven UTC-Einstiegswochen der jeweiligen Reihe. Wochen werden je Reihe neu bestimmt. Die Stresswerte der Börsen sind daher nicht addierbar.

| Signal | Markt | Trades | Gewinner | Netto | Doppelte Kosten | Stress |
|---|---|---:|---:|---:|---:|---:|
| Short | Binance | 23 | 8 | −12,70 | −13,85 | −33,45 |
| Short | OKX | 4 | 3 | +15,86 | +15,68 | −4,21 |
| Short | Gesamt | 27 | 11 | +3,16 | +1,83 | −26,72 |
| Long | Binance | 52 | 14 | −33,25 | −35,80 | −72,49 |
| Long | OKX | 16 | 3 | −5,36 | −6,08 | −29,17 |
| Long | Gesamt | 68 | 17 | −38,61 | −41,88 | −89,08 |

Beim Short entfielen +9,92 USDT auf AVAAI. Ohne diesen einzelnen Gewinner blieben −6,76 USDT. Beim Long federten +30,34 USDT Funding die Kursverluste von 65,67 USDT ab. 50 von 68 Long-Trades erreichten die Verlustschwelle. Die beiden [neuen Tests](family.csv) liefern jeweils Holm-korrigiert p = 1,00 über die 138 registrierten Versuche. Das bisherige Verfahren verwendet 20.000 Bootstrap-Ziehungen in Vierwochenblöcken auf den zentrierten Wochensummen. Beide Tests sind explorativ. Die historischen Daten wurden bereits mehrfach verwendet.

## M14.05 · Unabhängige Prüfung

[Validierungsprotokoll](VALIDATION.md) und rein lokaler Abgleich von Signal, Gebotskurs, Menge, Ausführungen, Gebühren, Funding und Netto. Das verbleibende Zeitfenster reicht für keinen belastbaren neuen Wirksamkeitsnachweis. Keine Automatisierung wurde eingerichtet.

## Reproduktion

Im Verzeichnis scripts/m14 mit den archivierten M13-Eingaben. study14.py prüft die Einstiegszeitpunkte gegen die unabhängige Referenz. ledger0 bis ledger300 enthalten pro Regel auch die Kandidaten ohne Signal. Die beiden Sammler für externe Daten sind für diesen Lauf entbehrlich.

```sh
python study14.py
python depth14.py
python -m unittest discover
python -m unittest discover -s independent14
```
