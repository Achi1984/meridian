# RE61 · Kauf nach Quartalszahlen

**Ablehnen.** Bei positiver erster Reaktion war das Ergebnis günstiger als beim Kauf nach jedem Bericht. Im früheren Zeitraum bleibt ein Verlust. Im späteren Zeitraum kippt das Ergebnis bei doppelten Kosten und Wegfall der fünf besten Wochen ins Minus.

[Ergebnisse](earn_scores.csv) · [SEC-Ereignisse und Ausschlüsse](earn_events.csv) · [Rechnung](earn.py)

| Zeitraum | Auswahl | Trades | Netto USD | Max. Rückgang | Netto doppelte Kosten | Doppelte Kosten ohne fünf beste Wochen |
|---|---|---:|---:|---:|---:|---:|
| 2015–2019 | positive Reaktion | 74 | −7,35 | 5,26 % | −72,00 | −129,20 |
| 2015–2019 | alle | 120 | −132,12 | 16,67 % | −230,59 | −301,46 |
| 2020–Nov. 2026 | positive Reaktion | 80 | +112,79 | 7,42 % | +37,84 | −41,70 |
| 2020–Nov. 2026 | alle | 168 | +98,09 | 15,85 % | −58,43 | −210,82 |

## Vorab festgelegte Regeln

Je Periode beginnen sechs unabhängige Anteile von 1.000 USD Gesamtwert für AAPL, MSFT, AMZN, GOOGL, META und NVDA. Die Gruppe besteht aus heute bekannten Überlebenden und ist eine explorative Auswahl. Geringere Handelsfrequenz, geringere Gebühren und andere Marktexposition können den Unterschied zur Kontrolle erklären.

Der erste Börsentag **nach** dem SEC-Einreichungstag muss über dem vorherigen Schluss schließen. Am zweiten Börsentag nach Einreichung wird zum Open gekauft. Genau fünf Sitzungen nach Einstieg wird zum Open verkauft. Die Kontrolle überspringt nur die Reaktionsbedingung. Bei den 288 Meldungen sind alle Fenster vollständig. Zeitstempel der SEC-Annahme in New York und Einreichungsdatum stimmen jeweils kalendarisch überein. Das Einreichungsdatum ist ein nachvollziehbarer Näherungswert für die Bekanntgabe. Es kann von der ersten Presseveröffentlichung abweichen.

Je Seite 5 Basispunkte proportional für Spread und Slippage plus 0,35 USD Mindestprovision, im Stress 10 Basispunkte plus 0,70 USD. Das ist eine Kostenannahme für sehr kleine Orders. Das Modell unterstellt Bruchteile und keine FX-Umrechnung, keine Steuern oder zusätzlichen Börsenkosten. Der Kauf reserviert alle Einstiegskosten. Splitbereinigte Open- und Schlusskurse, Bruttodividenden ab Ex-Tag bei Bestand vom Vortag, auch bei Verkauf am Ex-Tag. Kein Hebel oder zusätzlicher Kapitaleinsatz. Täglicher Drawdown mit offenen Positionen zu Schlusskursen. Konzentrationsprüfung auf Basis unveränderter USD-Beiträge je Trade oder ISO-Ausstiegswoche.

## Quellen und Nachrechnung

Die [SEC-Submissions](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) wurden aus den am 27.12.2026 verfügbaren JSON-Dateien übernommen. Je CIK den [Hauptdatensatz](https://data.sec.gov/submissions/CIK0000320193.json) und die zeitlich passenden in filings.files genannten Teildateien berücksichtigen. Aus 293 Meldungen vom Typ 8-K mit Item 2.02 zwischen 01.01.2015 und 30.11.2026 verbleiben 288, genau vier je Titel und Kalenderjahr. CIK und Accession sind im Ereignisregister enthalten. Google und Alphabet am 22.10.2015 zählen einmal. Die vier Sondermitteilungen wurden nach Inhalt vor der Renditeberechnung ausgeschlossen.

- [Apple, Prognose 02.01.2019](https://www.apple.com/newsroom/2019/01/letter-from-tim-cook-to-apple-investors/)
- [Nvidia, Prognose 28.01.2019](https://nvidianews.nvidia.com/news/nvidia-updates-financial-guidance-for-fourth-quarter-of-fiscal-year-2019-6747502)
- [Nvidia, vorläufige Zahlen 08.08.2022](https://nvidianews.nvidia.com/news/nvidia-announces-preliminary-financial-resultsfor-second-quarter-fiscal-2023)
- [Alphabet, Segmentänderung 20.04.2023](https://www.sec.gov/Archives/edgar/data/1652044/0001652044-23-000034-index.htm) und [regulärer Quartalsbericht](https://abc.xyz/assets/a7/5b/9e5ae0364b12b4c883f3cf748226/goog-exhibit-99-1-q1-2023-19.pdf)

[Preisarchiv vom Dezember 2026](https://github.com/Johnbrick123/sp500-data/releases/tag/snapshot-2026-12), 2.995 gemeinsame Handelstage bis 30.11.2026. Nur der eingefrorene Ausschnitt wird ausgewertet. Das optionale Skript earn_extract.py rekonstruiert das Register ausschließlich aus lokalen historischen SEC-Snapshots im Unterordner earncache. Die Simulation verwendet das enthaltene Register ohne neuen SEC-Abruf. Python 3.11 oder neuer mit pandas, NumPy und pyarrow.

```sh
python -c "import fetch; fetch.files()"
python earn.py
python -m unittest -q earn_test
```

Vier Tests prüfen Kalender, Abdeckung, Reaktionsbedingung, fehlenden Einfluss eines späteren Exitpreises auf die Signalauswahl und eine separate Renditerechnung. Das erzeugte Journal earn_trades.csv trägt im Referenzlauf die SHA-256-Prüfsumme 91178ead91d6d2ebd9a17b3b06c4d44a00c67d8cc321bf774d3d7b5570cfcdb6.
