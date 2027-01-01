# QT201–220 · Welche Ergebnisse tragen über die besten Trades hinaus?

[Auftrag #3533](https://github.com/Achi1984/meridian/issues/3533) · [314 Registereinträge](ranking.csv) · [86 Einzelabrechnungen auf Strategieebene](ledger_stats.csv) · [BTC41–50](https://github.com/Achi1984/meridian/pull/3538)

**Entscheidung vom 1. Januar 2027** · Keiner der untersuchten Kandidaten ist für einen neuen Betrieb freigegeben. Das bestehende ALGO-Paperkonto und die Fib-Demo liefern Beobachtungsdaten. Die BTC-Filtervariante wird wegen der drei negativen Zusatzzeiträume zurückgestellt. RE134 bleibt als Vergleich der Risikosteuerung nützlich. Alle Änderungen betreffen ausschließlich die Forschung.

## QT201–205 · Rangliste nach Belastbarkeit

Die Grundgesamtheit ist das Projektregister vom 30. Dezember 2026. 316 Zeilen enthalten 314 eindeutige IDs. Zwei doppelt geführte IDs werden nach Abgleich der maßgeblichen Ergebnisfelder nur einmal gezählt. Das Register enthält Konten, Modelle und verwandte Varianten. Es gibt keine gemeinsame Bezugsgröße für Rendite, Kapital und Beobachtungsdauer. Innerhalb einer Klasse sind alle Einträge gleichrangig und nach Kennung sortiert. Der ursprüngliche Prüfvermerk und Datenzeitpunkt stehen je Zeile in der Tabelle. Für historische Forschungsmodelle außerhalb des Registers gelten die separaten Vergleiche unter QT206–215.

| Klasse | Zahl | Interpretation |
|---|---:|---|
| A | 2 | Positiv auch nach Entfernen der drei größten Gewinner. Beide mit weniger als 30 Abschlüssen. |
| B | 41 | Positiv, nach Herausnahme der drei größten Gewinner höchstens null. 19 haben überhaupt nur ein bis drei Abschlüsse. |
| C | 128 | Kein positives Nettoergebnis in der einordnungsfähigen Stichprobe. |
| U | 126 | 107 mit offenem Beleg, 14 ohne Abschluss, 5 ohne vollständige Konzentrationsprüfung. |
| P | 7 | Vom Register geschützt. Keine neue Bewertung. |
| X | 10 | Acht bereits im Forschungsarchiv, zwei zurückgestellte Kontrollen. |

Die Klassen fassen die vorhandenen Auditentscheidungen zusammen. Auf Marktentwicklungen nach dem jeweiligen Erfassungszeitpunkt lassen sie sich nicht übertragen. qt60_status behält den alten Ledger-Status. qt220_ledger zeigt, ob die komplette Einzelreihe für diese Gegenrechnung vorliegt. Fehlende Beträge bleiben leer. Keine Addition zwischen Varianten oder Währungen.

## QT206–210 · Konzentration und Marktphasen

[Zeitfenster, Benchmarks und Konzentration](history.md). Bei gleichem Risikoziel und einer Sitzung Verzögerung liegt RE134 in drei der fünf jüngeren Kalenderjahre vor RE81. Die durchschnittliche jährliche Differenz liegt bei −0,05 USD pro neu angesetzten 1.000 USD. Unter Kostenstress verbleibt ein Sieg. Residual Momentum erreicht nach 53 Wochen 1.637,80 USD mit 47,96 % maximalem Rückgang. Ohne die fünf besten Wochen verbleiben 630,96 USD. Diese Diagnose misst die Abhängigkeit von einzelnen Wochen und ist keine handelbare Variante.

## QT211–215 · Kapital und Kosten

[Rechnung je Modell und Kursbeleg](capital.md). Die Gewinnschwelle für ALGO 120 mit BTC-Filter bei einer Minute Verzögerung und 1.000 USDT Nominalgrenze lag 2024 bei 5,09 Basispunkten je Seite, 2026 bei 19,64. Die angesetzten 7 Basispunkte sind damit in einem Zeitraum bereits zu teuer. Eine dauerhafte Kostenreserve ist offen.

## QT216–220 · Gegenprüfung der beiden vorderen Registereinträge

| Reihe | Abschlüsse | Netto | Rest ohne drei beste | Ohne besten UTC-Tag | Zweite Hälfte¹ |
|---|---:|---:|---:|---:|---:|
| ALGO 120 Paper, USDT | 9 | +68,42 | +8,70 | +41,73 | +43,50 |
| OKX Fib 15m Demo, USDC | 26 | +1,0553 | +0,1088 | +0,6481 | −0,0638 |

¹ Sortiert nach dem vorhandenen Abschlusszeitpunkt, ab Index floor(n/2). Die zweite Hälfte überlappt den ursprünglichen Auswahlzeitraum und ist kein unabhängiger Test. Beim ALGO-Paperkonto stammen die Zeitpunkte aus QT60 einschließlich Meldeverzug. Der BTC-Filter aus den historischen Simulationen war in diesem Konto nicht aktiv.

- QT216 prüft die Summen und den verbleibenden Betrag nach Weglassen der drei größten Gewinne. Bei weniger als drei Gewinnen entfernt das Register nur positive Beiträge. Für die Spalte omit3 der separaten Gegenrechnung entfallen immer die drei höchsten Einzelwerte, bei kürzeren Reihen sämtliche Werte.
- QT217 prüft UTC-Tage, zweite Hälfte und den höchsten absoluten Rückgang der kumulierten Nettoergebnisse ab null. Dieser Rückgang in Kontoeinheiten lässt offene Positionen außen vor.
- QT218 gleicht die 85 vorhandenen Verläufe aus QT60 und zusätzlich die [26 Fib-Demo-Abschlüsse](fib_trades.csv) mit dem Register ab. Die Demo wird aus Bruttoergebnis, beiden Gebühren und Funding nachgerechnet.
- QT219 vergleicht den [ALGO-Stand](https://github.com/Achi1984/meridian/blob/c5b7197a0b9e9c591034309797439361d8ad9da9/state.json) um 14:30 UTC und den [Fib-Stand](https://github.com/Achi1984/meridian/blob/6c45539e8a94bc155e9ed89098cfbfabd90e2587/fib-demo.json) um 14:37 UTC am 1. Januar. Beide liefern unveränderte Abschlusszahlen und Nettosummen. Keine neuen Bestätigungstrades.
- QT220 hält fest, dass weder die kleinen Stichproben noch die historischen Kontrollrechnungen eine neue Zuteilung begründen. Geschützte Einträge, Paperbots, M19.183 und iOS bleiben unverändert.

## Reproduktion

Vollständiger Git-Checkout mit den in [run.sh](run.sh) benannten historischen Objekten, Python 3.11+, pandas und NumPy. In research/qt201-220 `sh run.sh --from-clone`. Bei bereits lokal vorliegenden vier Eingaben reicht `sh run.sh`. Prüfsummen sichern den Registerstand und die beiden späteren Momentaufnahmen. 15 lokale Tests. Die separat verlinkten Auszüge früherer Forschung sind mit ihren Prüfsummen hinterlegt.

Optional `python check_refs.py` mit ../sa41-60 sowie den Modulen aus [Copilot #3537](https://github.com/Achi1984/meridian/pull/3537) bei 01498764636094ff15b5f063d06490bd6c1a5206 und [Claude #3536](https://github.com/Achi1984/meridian/actions/runs/53154305862) auf PYTHONPATH. 15 Referenztests. Beide Implementierungen liefern übereinstimmende Teilkennzahlen über alle 1.288 Einträge der 86 Reihen. Sie verwenden dieselben Eingangsdaten.
