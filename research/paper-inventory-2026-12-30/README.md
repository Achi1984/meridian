# Paper-Inventur vom 30.12.2026

**Entscheidungsvorlage.** Alle Angaben gelten für die fixierten Quellstände. Das Skript liest lokale Dateien und Git-Objekte. Es ändert keine Schedule-, Konto-, Strategie- oder Orderkonfiguration.

## Ergebnisse lesen

- [workflows.csv](workflows.csv) umfasst 85 Cron-Definitionen auf main und 14 weitere Workflows mit Folgeauslösung. Von diesen 99 Einträgen melden die [Laufdaten](runs.json) 69 aktive Zeitpläne, sechs aktive Folgejobs ohne eigenen Zeitplan sowie 16 deaktivierte Zeitpläne und acht deaktivierte Folgejobs. Ein Workflow mit beiden Auslösern zählt nur einmal, unter Cron. GitHubs Status „active“ sagt nichts darüber aus, ob der nächste Cron-Termin noch im Kampagnenfenster liegt.
- [variants.csv](variants.csv) umfasst 316 Zeilen. Es gibt 193 aus Einzelereignissen summierte Zeilen einschließlich leerer Journale, 18 historische Einzelsummen, 63 Aggregate, 35 ohne verwertbare Zahlen und 7 ausgenommene Zeilen. Auch Gegenproben, Teilmengen und Schattenrechnungen sind enthalten. Ihre Ergebnisse dürfen nicht summiert werden. Die Zahl der Zeilen ist keine Bot-Anzahl.
- Die drei zusätzlichen BTC-Vergleiche laufen unter dem nachgelagerten Workflow btc-direction-forward.yml. Sein eigener Lauf 52851149176 war erfolgreich. Der Dashboard-Audit ist ein separater Wächter. Die kontrollierten Strategien Original und Quartil kommen mit zwei eigenen Startzeitpunkten vor. Für die Zählung der Stop-Kandidaten nach `strategy_id` deduplizieren.
- Rein beobachtende Jobs und unabhängige Forschung ohne fortgeschriebenes Konto erscheinen auf Workflow-Ebene. Archivierte Artefakte, private Konten und einzelne Zweige außerhalb des erfassten Umfangs sind keine nachgewiesenen Nullergebnisse. Die externen cubrik-Agents D2, Aurum und MT, D2-Executor, MT und Listing-Short, Funding Spread V4 Stage B und ME1 sind ausgenommen. Geschützte Tracker sind nur zur Zuordnung benannt. Der Meridian Exit Monitor simuliert BTC/WLD mit öffentlichen Berichten gemäß scripts/exit-monitor/run.mjs. Dieser Dashboard-Job ist separat vom geschützten ME1 (#3225) erfasst.

## Entscheidungen

Von 316 Zeilen entfallen 63 auf Archive (50 in deaktivierten Workflows und 13 in aktiven), sieben auf Schutzbereiche. Bei den übrigen 246 Zeilen führen die beiden doppelt erfassten BTC-Kontrollen zu **244 eindeutigen Strategie- und Vergleichs-IDs**. Darunter sind 18 historische Gegenproben und 14 Einträge ohne verwertbare Zahlen. Zwölf STOPPEN-Zeilen repräsentieren **zehn unterschiedliche Regeln**. 234 IDs bleiben unentschieden. Keine Variante weist alle Behaltebedingungen nach. Die Zahl der IDs misst keine unabhängigen Handelschancen. Beispielsweise berichten ALGO-240 und die ALGO-2-%-Reversal-Reihe in Lab150 dieselben acht Ergebnisse in verschiedenen Quellen.

**Grenze der Zählung.** Die Top-100-Kapazitätsprobe umfasst 129 einzeln betrachtete Chancen ohne Portfoliogrenze (−108,29 USDT, Profitfaktor 0,61). Sie ist kein eigenes laufendes Konto. Auch die 14 negativen und vier positiven historischen Forward-Lab-Varianten liefern keine belegten fortgeschriebenen Kontostände zum Stichtag. Die negativen Modellreihen erfüllen rechnerisch die Verlustschwelle, lösen aber keine Deaktivierung eines fremden oder gemeinsam genutzten Workflows aus. Die Entscheidungsvorlage trennt sie von den zehn Stoppkandidaten.

| Gruppe | Grundlage | Konsequenz für die Vorlage |
|---|---|---|
| Top 100 | Runner, Early, beide Stable-Arme und Breadth original/noUsdPegs sind nach mindestens 30 Abschlüssen negativ. | Sechs Kandidaten im selben Folgejob. Weitere dort enthaltene Studien sind offen. |
| Maker | Maker108 hat 32 Ausstiege mit −279,76 USDT. V12.136 hat laut Kontostand 39 Abschlüsse mit −219,84 USDT. | Zwei Kandidaten. Der Schatten V12.136 hat kein vollständiges Einzeljournal. Bei beiden gibt es offene Positionen. |
| BTC Single-Entry | Original und Quartil im [2025-Bericht](../BTC-ENTRY-QUARTILE.md) nach Kosten −81,65 und −26,93 USDT. | Zwei Kandidaten in vier Zeilen. Die Kontrollen dienen weiterhin dem Directional-Vergleich. |

Die BTC-Zuordnung folgt dem 1.000-USDT-Einzelkonto mit 5 USDT Stoppbudget, 500 USDT Obergrenze, 5 bp Gebühren und 3 bp Slippage je Seite plus Funding. Original verwendet `replay`, Quartil zusätzlich `confirms`. Die Vorwärtsstudien verwenden die fixierte Engine a4bbe38d2c28fe56760864f7a67b5aff158de9d9. Replay, Quartilsfilter und Regime-Modul sind identisch zum untersuchten main. Das sind dokumentierte historische Ergebnisse, kein neu ausgeführter Backtest. Die Regel Directional sowie BTC-Regime-Hybrid Long-only haben keinen zugeordneten negativen Jahrestest.

19 Vergleichszeilen haben negative Jahrestests anderer Handelsplätze oder abweichender Ausführung. Diese Grenzfälle erfordern eine Entscheidung. Das betrifft insbesondere ALGO 240 mit V12.151 und V12.176 mit V12.177. Letzteres vergleicht den Arm „Volumen + Buch + OI“ auf Binance mit OKX. V12.180 nutzt denselben Job mit eigener Logik. V12.156 hat eine andere Schwelle als die 2-%-Konten, ENA fehlt im Jahrespanel. Andere Haltedauern erben kein Ergebnis von 240 Minuten.

### Vorlage nach 30 Tagen ohne neuen Trade

Zwei Zeilen aus einem Workflow sind zur Entscheidung fällig. Sie bleiben UNENTSCHIEDEN. Die Vorlage löst keine Order oder Deaktivierung aus.

- Sechs weitere Zeilen zu BTC Compound sind bereits archiviert. Das Entscheidungsprotokoll und die gesperrten Einstiege in `btc_compound_paper.py` bestätigen den Status. Es gibt keine offene Long-Position. Long hat je Größenmodus einen Abschluss am 30.11. um 09:00 UTC. Offene Einstiege fehlen. Ungeklärtes Funding betrifft das Netto, die Handelszeit ist belegt. Beide Long-Stopp-Kontrollen sind in zwei Größenmodi seit 30.11. um 20:00 UTC leer. Der Datenstand reicht am 30.12. bis zur 21-Uhr-Kerze. Der jüngste Workflow-Lauf ist fehlgeschlagen.
- Funding Carry hat zwei Arme. „always“ hält 0,0066 BTC aus der ersten Entscheidung am 29.11. um 17:00 UTC. Der Einstieg folgt aus einem Kauf, keinem Austritt und 90 gehaltenen Perioden bei 91 Beobachtungen. „filtered“ hat keinen Einstieg. Die letzte Modellentscheidung war am 29.12. um 17:00 UTC.
- **Zusätzlicher Belegfall**. Wallet confirmation ist am 30.12. zur Belegprüfung fällig. Seit 30.11. gibt es keine angenommene Entscheidung im Bericht. 2.204 Lücken und der Verwaltungsmodus lassen keinen sicheren Schluss auf Inaktivität zu.
- **Wallet copy** hat trotz null Abschlüssen am 03.12. um 15:29 UTC eine Position verändert. Der früheste Prüftermin ist der 02.01.2027.

### Historische Datenlücke im Forward Lab

Die 18 Forschungsvarianten aus forward-lab beziehen sich ausschließlich auf [Lauf 51878864258](https://github.com/Achi1984/meridian/actions/runs/51878864258) vom 26.12.2026. [Historische Zusammenfassung](forward-20261226.json) enthält die Ergebnisse des damaligen report.json mit zusätzlich berechnetem Profitfaktor, letztem Ausstieg und Ergebnis ohne die drei größten Gewinner. Beim Abgleich stimmen 6.696 Modellabschlüsse in 46 Marktdaten-Dateien mit allen 18 Summen überein. Das sind 1.116 Signale mit jeweils sechs überlappenden Ausführungsvarianten. Vier Varianten lagen nach Modellkosten positiv, eine blieb auch bei doppelten Kosten positiv. Ohne späteren Nachweis lässt sich daraus kein Urteil zum Stichtag ableiten. Alle 18 sind als historisch mit fehlender Fortschreibung gekennzeichnet.

Das optionale Argument `--prospective /pfad/zum/prospective.zip` überprüft das [Archiv 17885161395](https://github.com/Achi1984/meridian/actions/runs/51878864258/artifacts/17885161395) und rechnet die historischen Einzelwerte erneut nach. Der SHA-256-Wert des ZIP ist 8cb10ae2a6bc94e91d17d3ad806d2d25ad5345491891fe3923a401f3dfedc947.

## Felddefinitionen

- `start_utc`, `data_utc`, `last_close_utc` und `run_utc` trennen Start, Datenstand, letzten belegten Abschluss und Erstellung des letzten bekannten GitHub-Laufs. Quellen stammen aus unterschiedlichen Minuten. `run_id` identifiziert den Workflow-Lauf, nicht zwingend den Erzeuger der Daten.
- `net_closed` ist realisiertes Ergebnis in `unit`. `net_incl_open` berücksichtigt offene Bewertungen gemäß Bericht. `costs` beschreibt das jeweilige Modell. `pre_funding_only` enthält vorläufige Werte ohne Funding. Unbekannte Beträge und undefinierte Profitfaktoren bleiben leer. Ein positiver Wert vor Funding qualifiziert nicht zum Behalten.
- Profitfaktor = Summe positiver Nettoabschlüsse geteilt durch den Betrag der negativen Summe. `ex_top3` entfernt bis zu drei größte positive Abschlüsse bei unveränderten Stückzahlen. `max_dd_pct` und `max_dd_amount` übernehmen den jeweiligen beobachteten Rückgang, keine Hochrechnung aus Ausstiegen. Innerhalb von Messlücken kann der tatsächliche Rückgang größer sein.
- `evidence` nennt die Datenform. `usable` kennzeichnet die Verwendbarkeit für diese Prüfung, keine Garantie der Datenvollständigkeit. Bei verkürztem Journal keine Schätzung von PF und Konzentration. Bei Stable ergeben Einstiegsausgabe aus Budget minus Rest und Ausstiegsbrutto × 0,998 die einzeln geprüften Endergebnisse. Je fünf offene Bewertungen sind vom realisierten Netto getrennt.
- STOPPEN ab 30 Abschlüssen bei negativem Netto oder PF unter eins, ebenso bei negativem zugeordnetem Jahresergebnis nach Kosten. BEHALTEN ab 30 Abschlüssen bei positivem Netto auch ohne die drei größten Gewinner. Andere Fälle bleiben unentschieden. `proxy_365_net` wird separat ausgewiesen. Archive und Schutzbereiche bekommen keine Maßnahme.
- `review_anchor_utc` und `review_basis` dokumentieren die Zeitbasis für `review_30d`. Maßgeblich ist der jüngste nachgewiesene Abschluss, Einstieg oder Teilumsatz, bei leeren Reihen der Start. Reine Preise, Signale, Funding und nicht ausgeführte Aufträge setzen die Frist nicht zurück. 21 IDs stützen sich auf Ausführungen oder Einstiege, 161 auf Abschlüsse, 14 auf den Start. Bei 54 fehlt eine belastbare Zeitbasis. Bei unvollständigen Daten ist das Datum nur der früheste Prüftermin. Vor einer Maßnahme den Zeitraum und offene Positionen erneut abgleichen. `end_date` ist für offene Prüfungen spätestens der 31.03.2027, gegebenenfalls das frühere dokumentierte Prüfende. Die Termine lösen keine Automatisierung aus.

## Reproduktion

Python 3.11 oder neuer und Git genügen. Ein lesbarer lokaler Git-Objektspeicher muss die in [refs.txt](refs.txt) fixierten 34 Datenstände enthalten. Der Generator prüft die [Eingabe-Prüfsummen](input-sha256.txt) von main, Paper-Dateien und den beiden Inventurlisten vor der Berechnung. Die Liste der Laufdaten kombiniert [GitHub Actions 52854681495](https://github.com/Achi1984/meridian/actions/runs/52854681495) und [52856395278](https://github.com/Achi1984/meridian/actions/runs/52856395278). Die Auswertung nutzt ausschließlich den Datenstand vom 30.12.2026.

- main 2c63df5d8f01330824ffa62b78c47f94be89cf96
- paper-dashboard-data bb7e6796032b8518ccc7fa0f5462fa855d70a76e

Im Projektstamm mit vorhandenen lokalen Quellextrakten und einem lokalen Git-Repository ausführen. Die Variablen MAIN, PAPER und CACHE bezeichnen deren Pfade. Das Ausgabeverzeichnis ist temporär.

```sh
report=research/paper-inventory-2026-12-30
out=$(mktemp -d)
python3 -B -m unittest discover -s scripts/paper_inventory -v
python3 -B scripts/paper_inventory/build.py --main "$MAIN" --paper "$PAPER" --cache "$CACHE" --out "$out"
cmp "$report/variants.csv" "$out/variants.csv"
cmp "$report/workflows.csv" "$out/workflows.csv"
```


## Reproduktionsnachweis

Am 30.12. UTC wurden beide Tabellen mit den im Repository nachgewiesenen Eingaben aus 34 fixierten Git-Ständen und dem historischen ZIP erneut erstellt (Git ohne Nachladen). Der byteweise Vergleich mit `cmp` war für beide Dateien erfolgreich. Das belegt die Reproduktion aus denselben Quellen. Der Stichtag liegt vor der Aktivierung von ME1 und vor den Stilllegungen.

| Ausgabe | SHA-256 |
|---|---|
| workflows.csv | `0c0b541510a6e60b653c3f0cf17ca6ef5977f874fb4a2dc114ca0153927d3a06` |
| variants.csv | `518672a6e706be6861432a1c869ba070062f901fa246b1c6acbb3e5332d6720d` |
