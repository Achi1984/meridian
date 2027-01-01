# QT301–320 · Lohnt sich die Kelly-Zuteilung nach BTC-Ausbrüchen?

[Auftrag #3569](https://github.com/Achi1984/meridian/issues/3569) · [Daten #3573](https://github.com/Achi1984/meridian/pull/3573) · [Konten](balances.csv) · [Entscheidungen](decisions.csv)

**Ergebnis** · Kein belastbarer Vorteil. Die einzige Zuteilung verlor 0,28 USDT. Drei Konten blieben vollständig in Cash. Die bekannten Zeiträume liefern eine historische Diagnose. Keine Aktivierung.

## QT301–305 · Vergleich

Unveränderter Kalender von BTC81–90 mit mindestens vier Tagen Abstand. BTC-Ausbruch über oder unter die vorherige 20-Tage-Spanne, drei Altcoins nach relativer Bewegung, Einstieg um 00:20 UTC, 72 Stunden Haltedauer. Steigendes BTC-Open-Interest zwischen 00:05 und 00:15 ersetzt die bisherige Taker-Bedingung. Die tatsächliche rechtzeitige Zustellung ist offen. Fehlende OI-Daten, abweichende Richtungen oder doppelte OI-Zeilen stoppen die Rechnung. Liquidationen bleiben wegen geringer Abdeckung außen vor.

## QT306–310 · Gemeinsame Margin

Je Konto 1.000 USDT, dreifaches Nominal, gleichmäßig auf drei Positionen verteilt. Historisches Funding plus modellierte Gebühren und Slippage von zusammen 11 oder 22 Basispunkten je Seite. 2025 liefert die Startstichprobe. Jede Entscheidung Januar bis November 2026 nutzt nur vorher abgeschlossene, im jeweiligen Szenario zulässige Korbergebnisse, auch ausgelassene. Beide Richtungen gemeinsam. Unter 30 Fällen oder bei nichtpositivem Mittel bleibt das Konto in Cash. Sonst maximiert wallet.weight den mittleren Logarithmus von 1 + f × Marginrendite für f zwischen null und eins. Davon ein Viertel mal n/(n+30), begrenzt auf 1 % des Kontos für den gesamten Korb.

## QT311–315 · Vier getrennte Simulationen

| Regel | Kosten je Seite | Zugelassen | Gehandelt | Kelly-Endwert | Feste 1 % |
|---|---:|---:|---:|---:|---:|
| Alle | 11 bp | 37 | 0 | 1.000,00 | 1.008,88 |
| OI steigt | 11 bp | 21 | 1 | 999,72 | 1.001,26 |
| Alle | 22 bp | 37 | 0 | 1.000,00 | 1.006,41 |
| OI steigt | 22 bp | 21 | 0 | 1.000,00 | 999,89 |

Bei einfachen Kosten sperrte der Filter 16 Termine. Sieben weitere hatten zu wenig Vorgeschichte, 13 keinen positiven Schätzwert. Das Kontrollkonto mit nachträglich gleicher mittlerer Gewichtung erreichte 1.000,02 USDT. Es dient nur dem Vergleich. Die entgangenen und vermiedenen Beträge im Kontenbericht beziehen sich auf einzelne Ereignisse bei 1 % des jeweiligen Kelly-Kontostands. Drawdowns messen abgeschlossene Körbe.

## QT316–320 · Ausführbarkeit und Gegenprobe

6. Juni 2026, Short ETH, STX und ALGO. 2,85 USDT Gesamtmargin, 8,55 USDT Nominal. Die sechs [Buchmessungen](altdepth.csv) lagen 28 bis 29 Sekunden vor Ein- und Ausstieg. Die Tiefe innerhalb 1 % lag jeweils über 69.000 USDT. Mindestorder, Rundung und tatsächlich erreichbarer Preis bleiben ungeprüft. depth_verified bleibt falsch.

Sieben Tests prüfen unter anderem das Zeitverhalten und die Budgetgrenze. Der unabhängige [Claude-Vergleich](https://github.com/Achi1984/meridian/actions/runs/53166676488) stimmte auf vier historischen und 500 synthetischen Kontopfaden überein.

## Reproduktion

Vom Repository-Stamm dieses PR mit Python 3.11+, Git, tar und curl. depth320 lädt sechs öffentliche Archive bei leerem Cache.

```sh
git fetch origin pull/3573/head
tmp=$(mktemp -d)
git archive 74626583ece7341e46e52751804045a7466c8131 research/btc81-90 research/btc91-100 | tar -x -C "$tmp"
cp -R research/qt261-280 research/qt281-300 research/qt301-320 "$tmp/research/"
cd "$tmp/research/qt301-320"
python -m unittest
python risk320.py
python depth320.py
```

Optional python check320.py mit budget_ref.py aus der Gegenprüfung im PYTHONPATH. Keine Änderungen an Betriebsdateien.
