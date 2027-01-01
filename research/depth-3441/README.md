# MT, ALGO 120 und RE134 · 01.01.2027

[Auftrag und Prüfumfang](https://github.com/Achi1984/meridian/issues/3441) · Keine neue Regel, keine Parametersuche, keine Änderungen an laufenden Konten, iOS oder M19.183. Sämtliche Fälle einschließlich negativer Befunde sind enthalten. Die historischen Daten sind bereits bekannt.

## MT · Der Vorwärtsverlauf wird nachträglich verändert

Drei gespeicherte Paperstände enthalten vier Abweichungen zwischen jeweils benachbarten Versionen. [Tabelle](mt.csv) in Basispunkten des Anfangskapitals, ohne Addition über Tage.

| Kurventag | Erster Stand | Späterer Stand | Differenz |
|---|---:|---:|---:|
| 21.12. | 0,986363 | 0,989688 | +33,25 bp |
| 22.12. | 0,988470 | 0,987512 | −9,58 bp |
| 30.12. | 0,987418 | 0,986706 | −7,12 bp |
| 31.12. | 0,982326 | 0,984279 | +19,53 bp |

22. und 31. Dezember waren beim ersten Abruf jeweils noch laufende UTC-Tage. Auch der jeweilige Vortag verändert sich. Am 1. Jänner um 03:46 UTC meldet das Modell −1,50 % seit 16.12. bei 17 Kurvenpunkten inklusive laufendem Tag, null Orders. Der 31.12. steht im neuesten Lauf bei −1,5721 %. Der Befund betrifft das GitHub-Modell, keine Aussage zum tatsächlichen cubrik-Konto.

[Vorwärtscode](https://github.com/Achi1984/meridian/blob/15feb1c02efd4a42205fb32ac414a1ac84a55bb7/scripts/backtest/mtrend_forward.py) lädt die Tagesdaten erneut, entfernt Zeitzonen und berechnet ab dem ersten Tag neu. Ohne damals verwendete Rohkurse bleibt die Ursache einzelner Abweichungen offen. Ein neues Gewicht profitiert erst von der folgenden Rendite, setzt aber Verfügbarkeit zum gerade ausgewerteten Schluss voraus. Dazu kommen implizit konstante Tagesgewichte bei nur wöchentlich kalkulierten Zieländerungskosten.

[Historischer Code](https://github.com/Achi1984/meridian/blob/5255565d08a038fd6d535f65b42e13c0a274f123/scripts/backtest/mt_history.py) überspringt Renditen bei nichtpositivem Vorkurs. Ein Wechsel von positiv zu negativ zählt, die Gegenbewegung aus negativen Kursen fehlt. Das ist bei Öl relevant. Endloskontrakte, Finanzierung und EWY-Abweichung der Demo getrennt prüfen.

**Folge:** Entscheidungstermin 16.06.2027 beibehalten. Für eine belastbare Bewertung zuerst zeitgestempelte, abgeschlossene Kurse je Markt und tatsächlich damals berechnete Gewichte unveränderlich sichern. Spätere Korrekturen als zweite Serie führen. Den historischen Verlauf nicht überschreiben.

## ALGO 120 · Neun geschlossene Long-Modelle

[Einzelwerte](algo.csv) mit konstanter Modellgröße 1.000 USDT, neun eindeutigen Paaren aus Einstieg und Ausstieg. Im Paperstand [V12.61](https://github.com/Achi1984/meridian/blob/3babd4ecf81508c3c5a79cd6801a0662f4bc2bd8/state.json) am 01.01. um 08:30 UTC weiterhin neun Abschlüsse und keine offene Position.

| Szenario | Netto USDT | Ohne drei beste | Positive Abschlüsse |
|---|---:|---:|---:|
| 7 bp je Seite | +68,42 | +8,70 | 7 |
| 14 bp je Seite | +55,76 | +0,29 | 6 |

Die Rangfolge wird je Szenario neu bestimmt. Funding bleibt einfach enthalten. Der 7-bp-Pauschalsatz trennt Slippage und Gebühren nicht. Im Stress würden auf den sechs verbleibenden Geschäften bereits rund 0,024 weitere Basispunkte je Seite den Rest aufzehren. Kein Schätzwert für reale Kosten.

Die Protokollierung lag 17,67 bis 38,04 Minuten nach den modellierten Einstiegen, Median 26,93. Die ersten vollständigen Minuten-Opens danach ergeben bei gleicher Paarung brutto +100,97 statt +81,08 USDT. Ein einzelnes Paar trägt +37,58 USDT zur Gesamtdifferenz von +19,89 bei. Fünf der neun Paare verschlechtern sich. Dieser Preisvergleich verändert weder die Signalfolge noch die Positionsbelegung und hat keine Orderbuch-, Funding- oder Fillbestätigung. Keine Aussage über einen Vorteil durch Warten.

**Folge:** Erst nach Signalempfang verfügbare Gegenseite und vollständige Tiefe an beiden Enden prüfen. Fehlende Ausführungen separat zählen. Keine neue Haltezeit suchen.

## RE134 · Drawdown und Rendite getrennt betrachten

[48 Jahreszeilen](re.csv) aus zwei getrennten TS61-Starts zu je 1.000 USD. Jeweils zwei Kostenstufen und zwei Ausführungszeitpunkte. Jahresanfang ist der vorherige Jahresschluss oder das Startkapital. Maximaler Rückgang ab dem höchsten bis dahin erreichten Wert im jeweiligen Jahr einschließlich Start. 2026 endet am 30.11. und bleibt außerhalb der Jahreszählung.

* Von 2015 bis 2025 hatte RE134 in 44 von 44 Jahresfällen geringeren Rückgang als RE81. Das sind elf Jahre mit vier verbundenen Rechnungen.
* Höhere Rendite in allen vier Fällen nur 2017, 2018 und 2022. Im Basisfall 2022 −6,51 gegen −17,07 %, 2023 +13,26 gegen +31,14 %. Januar bis November 2026 +0,92 gegen −0,16 %.
* Über das gesamte jüngere Fenster 2020 bis November 2026 maximaler Rückgang im Basisfall 10,02 gegen 23,08 %. Beide Portfolios haben unterschiedliche Risikoexponierung. [TS97](https://github.com/Achi1984/meridian/pull/3348) findet bei ähnlicher Cash-Reserve im Stress keinen Renditevorsprung. Eine nachträgliche Volatilitätsangleichung über das gesamte Testfenster wäre im Voraus nicht handelbar.

**Folge:** RE134 als defensive Referenz behalten. Ein Timing-Vorteil ist damit nicht belegt.

## Was aus den Foren verwertbar war

| Diskussion | Umsetzung in der Prüfung |
|---|---|
| [Elite Trader](https://www.elitetrader.com/et/threads/back-adjust-futures-contract-roll-for-charting.366101/) zu Roll-Lücken | MT auf Endloskurse und Vorzeichenwechsel geprüft. Einzelfälligkeiten und Rollkosten fehlen. |
| [QuantConnect](https://www.quantconnect.com/forum/discussion/14396/backtesting-results-differ-greatly-from-research-notebook-results-with-the-exact-same-strategy/) zu Schlusskurs und späterer Ausführung | Für ALGO beide Handelsschritte zeitlich gepaart. |
| [Portfolio123](https://community.portfolio123.com/t/new-functions-released-tradesin-slippagevar-slippageadv/76836) zu variabler Slippage | Kostenempfindlichkeit ermittelt. Keine Aktien-Kostenschätzung auf OKX übertragen. |
| [Bogleheads](https://www.bogleheads.org/forum/viewtopic.php?t=302333) zur Volatilitätssteuerung | RE134 separat nach Kalenderjahren ohne nachträgliche Risikoskalierung ausgewiesen. |

Die Beiträge liefern Prüffragen. Alle Meridian-Zahlen stammen aus den unten fixierten Projektständen.

## Nachrechnung

In einem Git-Klon mit den in [inputs.sh](inputs.sh) angegebenen Git-Objekten (einschließlich PRs #3278 und #3292 sowie paper-dashboard-data) in diesem Ordner mit Python, pandas und numpy ausführen. In einer frischen Arbeitskopie arbeiten, da lokale Eingabedateien erzeugt werden.

```sh
sh inputs.sh
python -m unittest -v test_depth
python depth.py
```

Die sechs Eingaben wurden über GitHub einzeln abgerufen und mit SHA-256 fixiert. Der Git-Export wurde syntaktisch geprüft. Fünf Tests bestanden. Unabhängige Nachrechnung bestätigt alle 48 Jahreszeilen, neun ALGO-Paare und vier MT-Revisionen. Separate Agentenaufträge [Claude #3442](https://github.com/Achi1984/meridian/issues/3442) und [Copilot #3443](https://github.com/Achi1984/meridian/issues/3443).

### Gegenprüfungen

* [Claude-Lauf](https://github.com/Achi1984/meridian/actions/runs/53115613356), Artefakt 18392246089. Beide MT-Quelldateien auf main 15feb1c und der Referenz 5255565d sind inhaltsgleich. Alle sechs synthetischen Tests auf der Referenz lokal wiederholt. Kein Vorgriff auf spätere Tageszeilen im Test. Intraday-Verfügbarkeit bleibt offen. Zusätzlicher Test mit festem 10-%-Longgewicht und synthetischen Preisen 10, −5, 10 reproduziert 1,00 → 0,85 → 0,85 ohne Kosten. Dies belegt die Asymmetrie, keine Schätzung ihrer historischen Größe. Aufruf im Repo mit `PYTHONPATH=../../scripts/backtest python check_oil.py`.
* [Copilot #3444](https://github.com/Achi1984/meridian/pull/3444), Stand eef40318d0e2c6614e0f90be59143670b028ca6b. Vier Referenztests bestanden. Für die neun tatsächlichen Modellabschlüsse den Pauschalsatz vollständig unter fees erfasst, kein zusätzlicher Slippage-Abzug, funding_pnl = −funding_paid. Die sechs verbleibenden Abschlüsse ergeben 0,28797874 USDT. Für `python check_copilot.py` das Verzeichnis research/algo-3441-copilot dieses Stands auf PYTHONPATH legen.
