# BTC, ETH, SOL und XRP als Long/Short-Paare

[Vorabregeln #2304](https://github.com/Achi1984/meridian/issues/2304) · [48 Ergebniszeilen](summary.csv) · [Ausschlüsse](gaps.csv)

**Kein Paarverfahren besteht die Hürde.** 7 von 48 Zeilen haben einen positiven Mittelwert, 3 auch bei doppelten Ausführungskosten. Ohne die fünf besten Paartrades bleibt keine positiv. Die beta-neutrale Gewichtung senkt den gemeinsamen Drawdown in 3 von 24 direkten Vergleichen und erhöht den Nettoertrag in einem. Die Vergleiche sind abhängig. Keine Summierung über Varianten, keine Aktivierung.

## Rotation über sieben Tage

1.000 USDT Gesamtnominal pro Paar. Mittelwerte in USDT je Paar, DD über den jeweiligen Block. Alle Kosten der beiden Beine enthalten.

| Block | Gewicht | Paare | Netto | DD | Doppelt | Ohne fünf | Kombiniert |
|---|---|---:|---:|---:|---:|---:|---:|
| 12/2021–2023 | gleich | 63 | −6,37 | 646,07 | −8,36 | −13,80 | −15,78 |
| 12/2021–2023 | Beta | 63 | −8,11 | 791,04 | −10,10 | −15,97 | −17,96 |
| 2024–11/2026 | gleich | 87 | +5,35 | 274,95 | +3,36 | −3,11 | −5,10 |
| 2024–11/2026 | Beta | 87 | +4,77 | 266,37 | +2,77 | −4,05 | −6,05 |

Im späteren Block bringt die gleichgewichtete Rotation bei sieben Tagen +465,80 USDT insgesamt. Davon kommen +406,98 USDT von der Short-Seite. Die fünf besten Paare tragen +720,85 USDT bei und übersteigen das gesamte Nettoergebnis. Bei sechs, 24 und 72 Stunden ist die Rotation in beiden Blöcken für beide Gewichtungen negativ.

## Versuchsaufbau

- Historische Simulation mit teilweise bekannter Historie aus [#2303](https://github.com/Achi1984/meridian/tree/69c1a058d8d5fe3eef8bf3280d08c175adb58c46/scripts/rotation). 2027 bleibt für einen unabhängigen Test reserviert. Keine Kontoverbindung, kein Zeitplan. UTC vom 01.12.2021 bis Ende 2023 und 01.01.2024 bis Ende November 2026. Ab jeweiligem Blockstart um 20:05 UTC im festen Abstand 1/1/3/7 Tage für 6/24/72/168 Stunden. Kein Überlappen innerhalb einer Variante. Bei Anschluss zuerst schließen, beide Umsätze bezahlen. Keine Verschiebung bei Lücken.
- strength kauft die stärkste und verkauft die schwächste 7-Tage-Entwicklung seit 20:00 UTC. funding kauft niedrigste und verkauft höchste zuletzt vor 20:00 UTC abgerechnete Rate. rotation kauft bei steigender CoinMarketCap-BTC-Dominanz (00 UTC D−2 gegenüber D−9) BTC und verkauft den schwächsten Altcoin. Bei sinkender Dominanz kauft sie den stärksten Altcoin und verkauft BTC. Nur wenn die letzte Long-Rate höchstens der Short-Rate entspricht. Gleiche Endwerte der gesamten Rangliste oder unveränderte Dominanz geben kein Signal. Sonstige Gleichstände alphabetisch im aufsteigenden Ranking.
- equal nutzt 500 USDT pro Seite. beta schätzt mit Konstante gegen BTC auf den letzten 60 vollständigen gemeinsamen Tagesrenditen bis 20:00 UTC aus 75 Tagen, ohne Lücken zu überbrücken. Long-Anteil = Beta Short / Summe beider Betas. Nur positive Betas, gleiche Paare und Termine für beide Gewichtungen. Keine Anpassung während der Position. Ex ante verschwindet das geschätzte BTC-Beta, reale Kursrisiken bleiben. Gleiches Kapital auf beiden Seiten gleicht das Beta nicht automatisch aus.
- Binance USD-M Open zu Ein- und Ausstieg, jeweils 5 bp Gebühr und 5 bp Spread/Slippage auf alle vier Umsätze. Historisches Funding zum stündlichen Markpreis mit Vorzeichen im Intervall (Eintritt, Austritt]. Positives funding_paid ist Aufwand. Doppelte Ausführungskosten lassen Funding unverändert. DD in USDT am Einstieg, zu jeder vollen Stunde und beim Schließen als gemeinsamer Rückgang beider Beine nach Kosten eines sofortigen Ausstiegs. Keine Erfassung zwischen den Messpunkten. Fixes Nominal ohne Wiederanlage, kein finanzierter Kontoverlauf oder Liquidationsmodell. DD kann 1.000 USDT überschreiten. Keine Garantie gleichzeitiger Ausführung.
- net, double, ex5 und double_ex5 sind Mittelwerte je Paar. Für jede Kostenstufe separat die fünf besten entfernen. total gilt je Zeile, mean_abs_beta zeigt den mittleren absoluten Modellrest am Einstieg. Mindestens 30 Paare und positive Mittel netto und im kombinierten Test in beiden Blöcken erforderlich. Fehlende Preise und unklare Fundingfolgen sperren beide Gewichte. Auch die erste Abrechnung nach dem Ausstieg wird auf Hinweise auf eine fehlende Abrechnung innerhalb des Trades geprüft. Das ist eine nachträgliche Prüfung der Datenqualität, kein Handelssignal. Die beiden Sechsstundenpaare mit SOL am 09.11.2022 entfallen dadurch. Insgesamt 38 Ausschlüsse vor Gewichtung. Der Journalvergleich umfasst 22.118 Zeilen inklusive beider Gewichte. no_signal enthält auch eine nicht erfüllte Fundingbedingung. Die vier heute bekannten Coins sind eine selektive Stichprobe.

## Reproduktion mit Python 3.10+

```sh
cat part*.csv > prices.csv
sha256sum -c inputs.sha256
python -m unittest discover -v
python study.py
sha256sum -c outputs.sha256
```

Der Workflow stellt ledger.csv mit beiden Beinbeiträgen und den Gewichten bereit. Optional in separater Kopie [Stundendaten](https://github.com/Achi1984/meridian/actions/runs/51335550426) entpacken oder python collect.py ausführen, anschließend python prepare.py /pfad/zu/rotation/daily.csv mit der hashgeprüften Datei aus #2303. Archivzeitstempel garantieren keine damalige Zustellzeit oder Revisionsfreiheit.
