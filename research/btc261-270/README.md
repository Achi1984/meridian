# BTC261–270 · Wenn ALGO und DOT gleichzeitig auslösen

Vorab #3782 auf #3771. 516 Signale an 463 verschiedenen Einstiegszeitpunkten im positiven BTC20-Regime über dem BTC-200-Tage-Mittel. 53 gemeinsame Zeitpunkte vor Prüfung der Füllung. Der Median der Korrelation liegt dort bei 0,845 gegenüber 0,681 an den übrigen 410 Zeitpunkten. Die Stichproben überlappen sich zeitlich. Aus der Differenz folgt keine Prognose.

BTC261–264 verwenden die SHA256-geprüften Minutenarchive aus BTC180, BTC210 und BTC220. Je 97 abgeschlossene 15-Minuten-Schlusskurse bis einschließlich Signal, eine Minute vor dem geplanten Einstieg. Pearson-Korrelation von 96 einfachen Renditen. UTC, Januar bis November 2023–26. 2022 gab es keine geeigneten Signale.

BTC265–268. Der gemeinsame Budgetanteil beträgt 1 / (1 + max(0, rho)). Ein einzelnes Signal erhält höchstens die Hälfte des ursprünglichen Budgets. Bei gleichzeitigem Start wird das verfügbare Budget vor Kenntnis der Füllungen gleich geteilt. Bei versetztem Start bleibt der alte Anteil stehen. Der neue erhält nur den Rest bis zur Einzelgrenze. Der Median des verfügbaren gemeinsamen Anteils ist bei gleichzeitigen Signalen 54,2 %. Beim Signal am 03.02.2025 um 00:16 UTC sind es 51,07 %. Dies ist eine feste Forschungsregel, keine Schätzung eines optimalen Portfolios.

BTC269–270. Copilot #3786 bei 3f863948 bestätigt alle 463 Korrelationen mit Toleranz 1e-10. Zwei lokale Tests, sechs Referenztests. Beide CSV-Dateien beim zweiten Lauf identisch. Getrennte Prüfung der relativen Schwäche in #3783 anhand der bereits feststehenden Residuen aus BTC260.

Python 3.11+, pandas, numpy und curl. Erster Lauf lädt öffentliche Archive. Ab Branchwurzel ausführen.

```sh
cd research/btc261-270
python correlation.py
python -m unittest
```

Optional mit corr_ref.py aus #3786 im Python-Pfad prüfen über `python -c 'from correlation import run; from corr_ref import corr; print(run(corr))'`.
