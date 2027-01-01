# QT361–380 · Was kostet der Richtungswechsel?

[Vorabregeln #3601](https://github.com/Achi1984/meridian/issues/3601) · [24 Szenarien](accounts.csv) · [Entscheidungen](ledger.csv) · [Datenabdeckung](coverage.csv)

**Entscheidung** · Kein Wechsel. Bei 3× verschlechterte der Ausstieg den Endwert gegenüber Halten um 1,58 USDT. Das Drehen kostete weitere 1,97 USDT. Alle festen Varianten bei 3× und 11 bp verlieren ohne den besten Korb. Keines der 24 Kelly-Konten beendet die Simulation im Plus. Die verglichenen Szenarien verwenden dieselbe bekannte Historie. Kein unabhängiger Nachweis und keine nachträgliche Auswahl des besten Hebels.

## QT361–365 · Abrechnung

Vier getrennte Konten je Hebel und Kostensatz. Halten von 00:20 bis Tag 3 um 00:20. Bei Rückfall um 04:00 schließt exit um 04:05, reverse schließt und dreht zu diesem Zeitpunkt. counter eröffnet ausschließlich die Gegenposition. Die drei Altcoins bleiben gleich und gleich gewichtet. Jeder Abschnitt zahlt seine eigenen Ein- und Ausstiegskosten und Funding gemäß [BTC121–130](https://github.com/Achi1984/meridian/pull/3605). 3 %, 3×, 5× und 10× bezeichnen das feste anfängliche Gesamtnominal relativ zum Kontowert und die drei Hebelszenarien. Marginanteile 1 %, 0,6 % und 0,3 %. Bei Drehung wird der verbleibende Anteil der ursprünglichen Margin verwendet, maximal 100 %. Gewinne erhöhen die zweite Position nicht. So bleibt der kombinierte Verlust im Modell auf das ursprüngliche Budget beschränkt. Keine garantierte reale Verlustgrenze.

## QT366–370 · Januar bis November 2026

Je 1.000 USDT bei 3×. Gebühren und Slippage zusammen 11 oder 22 Basispunkte je Seite. Rückgang auf Basis abgeschlossener Körbe.

| Ansatz | Ereignisse | Fest 11 bp | Fest 22 bp | Max. Rückgang fest 11 bp | Kelly 11 bp | Zuteilungen |
|---|---:|---:|---:|---:|---:|---:|
| Halten | 37 | 1.008,88 | 1.006,41 | 0,75 % | 1.000,00 | 0 |
| Ausstieg | 37 | 1.007,30 | 1.004,84 | 0,84 % | 999,34 | 3 |
| Nur Gegenposition | 7 | 997,95 | 997,49 | 0,30 % | 1.000,00 | 0 |
| Drehen | 37 | 1.005,33 | 1.002,44 | 0,93 % | 996,35 | 4 |

## QT371–375 · Portfolio-Kelly

Das Gewicht basiert ausschließlich auf fertigen Ereignissen ab 2025 einschließlich ausgelassener zulässiger Chancen. Je Ereignis ein gemeinsames Ergebnis für alle drei Coins und gegebenenfalls beide Richtungen. Der Mindestabstand beträgt vier Tage. Vor 30 Fällen oder bei nichtpositivem Mittel bleibt das Konto in Cash. Sonst ein Viertel des empirischen Logoptimums in [0,1] mal n/(n+30), begrenzt auf 3 % geteilt durch Hebel. Für isolierte Gegenpositionen liegen fünf Startfälle und sieben spätere Ereignisse vor. Die Mindestzahl wird nie erreicht.

Die archivierten Stände QT140 haben keine gemeinsame Renditeperiode. RE134 endet am 30.11.2026, MT beginnt am 16.12. und ALGO 120 am 21.12. Die Zeitgrenzen sind nur eine Obergrenze für Synchronität. Kein gemeinsames Gewicht für diese Strategien, keine Nullauffüllung.

## QT376–380 · Gegenproben und Reproduktion

[Claude #3602](https://github.com/Achi1984/meridian/actions/runs/53175891164) prüfte die Restbudgetformel. check380.py mit budget_ref.py im PYTHONPATH stimmt bei allen Drehungen 2025/26 und 1.000 synthetischen Fällen überein. Sechs Tests prüfen unter anderem die 18 Vergleichskonten gegen BTC130, Budget und Zeitfolge.

Vom Repository-Stamm dieses PR mit Python 3.11+, pandas, NumPy, Git und tar. Die letzten Schritte zur Kalenderprüfung benötigen die historischen Git-Objekte der QT140-Reproduktion.

```sh
set -e
git fetch origin pull/3605/head
tmp=$(mktemp -d)
git archive e1c22cb7c5385b2c89e91ff0c1df8ce2b7246662 research/btc121-130 | tar -x -C "$tmp"
cp -R research/qt261-280 research/qt361-380 "$tmp/research/"
(cd "$tmp/research/qt361-380" && python wallet380.py && python -m unittest)
d="$tmp/research/qt121-140"
mkdir -p "$d"
git show ebcc356fabcc8023e0045d1e49bb78a7d7af654f:research/ts61/daily.csv.gz > "$d/daily.csv.gz"
git show c046998b369e0b828b5e715c3ff1c4ed936f279e:state.json > "$d/algo140.json"
git show bf5ee9b4a843a7306640b07a3438cbe5b5c53261:meridian-forward-mt.json > "$d/mt140.json"
(cd "$tmp/research/qt361-380" && python coverage380.py)
```
