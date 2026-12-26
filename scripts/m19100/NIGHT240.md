# Meridian · Nachtlauf 27.12.2026

[Vorabplan #2778](https://github.com/Achi1984/meridian/issues/2778) auf [#2776](https://github.com/Achi1984/meridian/pull/2776). Isolierte Forschung. Keine Änderung an Paperbots, Konten, Zeitplänen der Bots oder Workflows. Kein Merge oder Deployment. 2027 bleibt gesperrt. Vorabregeln und Vorjahre beibehalten, keine Auswahl nach Ergebnis. Die folgenden Resultate sind historische Simulationen.

## M19.211–215 · Verlustwochen

- 211 · [Konten](losses215.csv) aus eingefrorenen M19.195-Signalen und Ausstiegen. Alle zwölf Läufe gegen Vorwerte und Claudes unabhängige Referenz aus [#2779](https://github.com/Achi1984/meridian/issues/2779) geprüft. Das umfasst Summen, Zahl negativer Wochen, Abzug der fünf besten Wochen und Drawdown einschließlich gleichzeitiger Verkäufe.
- 212 · Wochen nach ISO-Verkaufszeit UTC für [2022–23](weekly_early215.csv) und [Binance](weekly_Binance215.csv) bzw. [OKX](weekly_OKX215.csv) ab 29.01.2024 bis einschließlich 30.11.2026. Nur der variable Teil der Rotation wechselt den Handelsplatz. Startkapital je 1.000 USDT, Gesamtkosten 7 bzw. 14 Basispunkte je Seite plus Funding, Drawdown realisiert.
- 213 · Im jüngeren OKX-Fenster bei 14 Basispunkten sind 24 von 53 aktiven Wochen für ALGO und 42 von 100 für die Rotation negativ. In 18 Wochen verlieren beide. Inaktive Wochen sind im Abgleich null. Die Rotation enthält ALGO, die Beobachtungen sind daher abhängig.
- 214 · [Zerlegung nach Einstiegsphase](phase215.csv). Über die 42 Verlustwochen verliert die Rotation 621,30 USDT. Darin entfallen 381,00 USDT auf Seitwärtspositionen und 134,28 USDT auf Ausbrüche. Weitere 106,02 USDT verliert der ALGO-Anteil. Diese nachträgliche Zerlegung ist kein Einstiegssignal.
- 215 · [Verlustabdeckung](coverage215.csv) durch sechs getrennte Trendkonten, jeweils 1.000 USDT. Abzug der fünf besten Wochen des jeweiligen Zusatzkontos bei unveränderten Positionen. Die Trendjournale stammen aus M19.205. Freie Mittel wurden nicht zwischen Konten verschoben.

## M19.216–230 · Datenqualität und Gegenproben

- [216–220](CARRY220.md) Spot und Short-Perpetual mit gleichem Anfangsnominal, Basiszerlegung, Funding, Kosten und Risiko. Alle 16 Nettowerte negativ. Die kompakten Exporte flows_BTC_220.csv und flows_ETH_220.csv enthalten die gefilterten Abschlüsse. Das vollständige Rohjournal mit beiden Regeln lässt sich mit carry220.py neu erzeugen.
- [221–225](CASCADE225.md) Datenabdeckung, feste Preisschwelle, Verzögerung, Haltezeit und Robustheit. Das lokale Liquidationsarchiv liefert keine BTC/ETH-Ereignisse für einen direkten Test. Der Preisproxy ist separat erfasst. Kein Rückschluss auf tatsächliche Zwangsverkäufe.
- [226–230](EXECUTION230.md) Archivabgleich, Spread, Fills, Latenz und Tiefe. 24 Orderbücher ohne zeitliche Übereinstimmung mit den 123 historischen Einstiegen. Kein empirischer Fill- oder Latenznachweis. Sichtbare Tiefe allein belegt keine Ausführbarkeit.

## Übergabe für die nächsten Blöcke

Der Stand audit/night240-start enthält die Vorarbeit bis M19.230. M19.231–240 und RE36–40 sind noch offen. RE26–35 ist parallel in [#2777](https://github.com/Achi1984/meridian/issues/2777) reserviert. Bei der Prüfung tatsächliche Ergebnisse statt bloßer Reservierung verwenden. Datenlücken bei Liquidationen und Ausführungen nur mit echten, zeitlich passenden Archiven schließen.

Für die weitere Auswertung ohne lokalen Cache liegen flows_{early,Binance,OKX}_{7,14}_215.csv vor. Jede Datei enthält zeitgestempelte Verkäufe der Originalkonten algo und 183 und neu mit halbem Budget berechnete algo_half und 183_half. Lotrundung und Teilausstiege sind berücksichtigt. PnL auf sechs Stellen gerundet. Zeitraum early vom 29.01.2022 bis Ende 2023, jüngere Fenster wie oben. Für die Kombination jeweils genau eine halbe Basis und einen halben Zusatz verwenden. Funding und Preisproxy haben anteilige Größen ohne Mindestlose. Deren geschlossene Geldbeträge skalieren linear mit 0,5. Bei gleichen Zeitstempeln erst saldieren. Nicht über Börsen oder Zeitfenster summieren. Verlustwochen, Kostenstress, Abzug eigener und gemeinsamer Top 5, unveränderte Hürden aus study145.qualifies und reale Datenabdeckung getrennt ausweisen. Keine Aktivierung.

## Reproduktion mit bisherigen Archiven

Im Verzeichnis scripts/m19100 ausführen. Für die isolierte Wiederholung der Kontoprüfung reichen die publizierten CSVs und die Referenzdatei. Die vollständige Neuberechnung benötigt die in M19.195 und RE21–25 beschriebenen Archive.

```sh
PYTHONPATH=../../research/m19240_claude python losses215.py /tmp
python controls205.py
python carry220.py /tmp
python cascade225.py /tmp
python handoff215.py /tmp
python -m unittest test_losses215 test_carry220 test_cascade225 test_execution230
```
