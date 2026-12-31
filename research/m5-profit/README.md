# M5.11–15 · Profitabilitätsprüfung vom 31.12.2026

Die [Inventur vom 30.12.](../paper-inventory-2026-12-30/README.md) enthält 316 Zeilen. Die Prüfung umfasst 107 Kontozeilen aus damals aktiven Workflows nach Ausschluss von Archiv- und Schutzfällen. Darunter sind 105 unterschiedliche IDs, weil zwei BTC-Kontrollen jeweils zwei Startzeitpunkte besitzen. Ergebnisse werden weder addiert noch als heutiger Betriebsstatus interpretiert. Stable A/B sind im historischen Stand noch enthalten.

99 Zeilen verfehlen mindestens ein Kriterium. Bei acht weiteren fehlen Belege. Kein Konto ist vollständig bestätigt. Schon eine zu kleine Stichprobe verhindert das Bestehen und liefert allein keinen Stoppgrund.

| Konto | Abschlüsse | Netto USDT | Ohne drei beste Gewinne | Doppelte Ausführungskosten | Fehlende oder verfehlte Zahlenkriterien |
|---|---:|---:|---:|---:|---|
| ALGO 120 | 9 | +68,42 | +8,70 | +55,76 | Anzahl |
| ALGO 240 | 8 | +41,70 | −23,38 | +30,46 | Anzahl, ohne Top 3 |
| WLD | 22 | +6,50 | −10,88 | +0,77 | Anzahl, ohne Top 3, Profitfaktor |

Für die drei Konten wurden alle 39 Abschlüsse einzeln auf Kosten und Funding geprüft. Handelssignale, Ausführungen und Mengen sind fix. Vom Netto wird einmal zusätzlich die Pauschale beider Seiten bei ALGO bzw. Gebühr und Slippage bei WLD abgezogen. Funding bleibt einmal mit Vorzeichen enthalten. Die Rechnung modelliert keine geänderten Fills oder Positionsgrößen bei höherem Kostenniveau. Für andere Konten bleibt der Stresstest offen.

## Ausführung im Projektstamm

```sh
python3 -B -m unittest discover -s scripts/m5_profit -v
python3 -B scripts/m5_profit/check.py > /tmp/m5-profit.csv
```

Der Bericht prüft die Prüfsummen beider Eingaben. Er enthält je Konto die verfehlten Kriterien in `failed` und fehlende Belege in `missing`. Gefordert sind mindestens 30 Abschlüsse, Profitfaktor über 1,3, positives Netto, positives Netto ohne die drei größten Gewinner, positives Netto bei doppelten Ausführungskosten und ein dokumentierter Drawdown unter 10 %. Die Drawdowns stammen aus den jeweiligen Messreihen der Inventur. Ein Stoppurteil der Inventur bleibt bestehen. Ausstehende Vergleiche mit einer vorab festgelegten Benchmark bei gleichem Risiko, ein unabhängiger Vorwärtstest und eine unabhängige Gegenprüfung werden explizit offen ausgewiesen. Diese historischen Daten wurden bereits zur Entwicklung verwendet. Die Prüfung kann keine Freigabe erteilen.

## Herkunft der Abschlüsse

[ALGO 120](https://github.com/Achi1984/meridian/tree/f6dd3f9f6935bcf2b171327e193f44b58c8a6747/events) und [ALGO 240](https://github.com/Achi1984/meridian/tree/c0d064adfda46fd89c788ceaa6bbcc1eb6938c06/events) verwenden die Ausstiege des Basiskontos aus den [fixierten Git-Ständen](../paper-inventory-2026-12-30/refs.txt). [WLD](https://github.com/Achi1984/meridian/blob/bb7e6796032b8518ccc7fa0f5462fa855d70a76e/wld-breakout-forward.json) verwendet baseline. Die Spalte source benennt Datei bzw. Index. Mit diesen drei Commits im lokalen Git-Objektspeicher lässt sich der Extrakt ohne Netzwerkzugriff nachbauen.

```sh
python3 -B scripts/m5_profit/extract.py > /tmp/m5-exits.csv
cmp /tmp/m5-exits.csv research/m5-profit/exits.csv
```
