# Einstieg nach US-Inflation und Arbeitsmarktbericht

[Vorabregeln #2300](https://github.com/Achi1984/meridian/issues/2300) · [Vergleiche](summary.csv) · [Merkmale bei Gewinnern und übrigen Fällen](effects.csv) · [Einzelgruppen mit Stress](splits.csv) · [Entscheidungen](decisions.csv)

**Der 4-von-7-Filter besteht keinen Abschnitt.** Er akzeptiert 114 von 121 Trendeinstiegen aus [#2299](https://github.com/Achi1984/meridian/tree/c9850dadd37618111710bb416209db040293a8f9/scripts/adaptive). Höheres Volumen und höhere Volatilität treten bei allen 121 auf, passende Marktphase bei 112. Diese Kriterien trennen kaum. Nur historische Exploration auf bereits bekannten Preisverläufen, keine unabhängige Bestätigung oder Änderung laufender Tests.

## ETH als Hauptvergleich

2025 bis 29.11.2026 mit dynamischem Stopp bleiben 27 von 28 Fällen. Der Filter entfernt den Short am 05.09.2025 (+31,07 USDT). Netto je Trade fällt von 7,21 auf 6,32, realisierter DD steigt von 28,58 auf 36,68, kombinierter Stress fällt von +0,08 auf −0,64. 2023–24 verbessert sich der Mittelwert von −6,37 auf −4,90, bleibt aber negativ. BTC mit dynamischem Stopp verschlechtert sich in beiden Abschnitten.

Einzelbefund aus 84 Vergleichen (7 Merkmale, 2 Märkte, 2 Abschnitte, 3 Ausstiege), ohne Signifikanzanspruch. ETH mit dynamischem Stopp im jüngeren Abschnitt: Die zur Position passende BTC-Dominanz war bei 13 von 22 Gewinnern und keinem der sechs übrigen Trades vorhanden. 13 passende Fälle (6 Long, 7 Short) im Mittel +11,39, kombiniert +1,90. Ohne Bestätigung +3,58, kombiniert −6,02. Bei den 20 passenden Fällen 2023–24 hingegen −3,91 und kombiniert −11,27. Keine zusätzliche Regel daraus abgeleitet. Die Einzelgruppen mit Stress sind eine nachträgliche Beschreibung.

## Zeitliche Trennung und Quellen

- 68 CPI/NFP-Termine mit mindestens einem ausgewählten Signal. Wie in #2299 Trend ab 30 bp Impuls, 08:30–08:44 New York, Einstieg 08:46, bekanntes Universum mit vollständigen Vierstundenfällen. Keine nachträgliche Änderung der Einstiege. Identische 363 Ergebnisse für 240 Minuten, bisherigen und dynamischen Trail. Keine Addition über Varianten, Märkte oder Abschnitte.
- Binance USD-M aus #2299. 45 Minutenschlüsse bis 08:44 einschließlich, Vergleich mit SMA30 und dessen Stand 15 Minuten zuvor. Standardabweichung einfacher Minutenrenditen und Volumensumme 08:30–44 gegen 08:15–29. OI 08:25 und 08:40 aus [Tagesarchiven](https://github.com/Achi1984/meridian/actions/runs/51325981468). Letzte abgerechnete Fundingrate vor 08:30 aus [#2295](https://github.com/Achi1984/meridian/tree/cbd2fdae6054273a68758211029649e72918d8be/scripts/flow). Neutral oder entgegen der Position zählt.
- [Externe Daten](https://github.com/Achi1984/meridian/actions/runs/51325763164): CoinMarketCap btcDominance um 00:00 UTC zwei Kalendertage vor dem Termin gegenüber dem Tag davor, also selbst seit Ende des jüngsten verwendeten Tages mehr als 24 Stunden Puffer. Anstieg unterstützt BTC Long und ETH Short, Rückgang umgekehrt. BTCDOM-Futures wurden vorsorglich abgerufen und nicht verwendet. Yahoo Finance SPY und QQQ jeweils Schluss gegenüber Eröffnung der letzten abgeschlossenen US-Sitzung vor dem Termin, beide in Signalrichtung. Keine späteren Tageskurse im Filter. Historische Archive belegen Beobachtungszeiten, keine garantierten damaligen Empfangszeiten oder revisionsfreien Datenstände.
- Je ein Punkt, mindestens vier erforderlich. Keine fehlenden Merkmale. Entscheidungen vor Einlesen der Resultate. Fix 1.000 USDT ohne Hebel, 5 bp Gebühr und 5 bp Spread/Slippage je Seite auf Umsatz, Funding wie #2299. net und double Mittel je Trade, total je Zeile, dd maximaler Rückgang nach geschlossenen Trades. Stress verdoppelt Ausführungskosten bei konstantem Funding. ex5 und double_ex5 streichen die fünf besten je Kostenstufe, leer bei höchstens fünf. Hürde in beiden Zeiträumen mindestens zehn je Richtung, kombiniert positiv, höheres Gesamtnetto bei höchstens gleichem DD gegen denselben ungefilterten Ausstieg. Keine Anpassung nach Ergebnis.

## Reproduktion im Studienordner

```sh
cat sample*.jsonl > features.jsonl
sha256sum -c inputs.sha256
python -m unittest discover -v
python study.py
sha256sum -c outputs.sha256
```

Optional zum Neuaufbau in separater Kopie die beiden externen Artefakte entpacken oder collect.py und interest.py ausführen. Dann python prepare.py /pfad/zu/scripts/adaptive /pfad/zu/scripts/flow mit den reproduzierten Studien aus #2299 und #2295 ausführen. Für die Offline-Auswertung genügen die eingecheckten Stichproben und outcomes.csv.
