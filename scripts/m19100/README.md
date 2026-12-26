# M19.96–100 · ALGO-Ausführungsaudit

[Auftrag #2660](https://github.com/Achi1984/meridian/issues/2660) · [Historische Sensitivität](baseline.json) · [Reproduktion](validation.json) · [unabhängiger Auftrag](https://github.com/Achi1984/meridian/issues/2661)

**Entscheidung am 26.12.2026** Alle drei Konten unverändert beobachten. Keine Ausweitung. Es gibt noch keinen abgeschlossenen Papertrade. Damit ist der reale Unterschied zum Eröffnungsmodell unbekannt. Für die spätere Gegenprüfung sind verpasste und offene Signale ebenso wichtig wie die Gewinne.

## M19.96 · Betrieb

Der stündliche Alarm prüft ab 21:58 Wien die vier letzten mindestens zwölf Minuten alten Viertelstunden, zusätzlich den aktuellen Writer. Warnungen bei Ausfällen, Datenfehlern oder fehlender Prüfbarkeit. Die private Beobachtung läuft weiter mit dem bestehenden Viertelstundentakt. Bei Ausfall des Alarmdienstes selbst gibt es keine garantierte Zustellung. Die Überwachung endet vor dem Jahreswechsel in Wien.

## M19.97 · Liquidität

Je Beobachterlauf eine unabhängige OKX-Stichprobe für ALGO-USDT-SWAP mit bis zu 50 Preisstufen je Seite. Geld- und Briefkurs, Spread, sichtbares Volumen in USDT sowie modellierter VWAP für eine gemeinsame Menge in Zehnerlosen nahe 1.000 USDT. Zu geringe Tiefe ergibt keinen VWAP. Die Stichprobe ab Minute sieben dient dem Liquiditätsvergleich. Sie ersetzt niemals das Orderbuch zur tatsächlichen Ausführung. Dessen zeitgleiche beste Kurse kommen weiterhin aus M19.92. Es gibt keine Echtgeldorders und keine Änderung der bisherigen Paperbots.

## M19.98 · Historische Ergebnisse in USDT

123 ALGO-Signale vom 21.03.2022 bis 20.12.2026, Startkapital 1.000 USDT je Konto. Zeitversatz einzeln, identische Trades, Entscheidungen und Budgets. Jede Zeitspalte zeigt die Veränderung gegenüber 7 bp je Seite. Ein Einstieg ab Minute sechs wäre im Paperbetrieb verpasst. Spätere Preise sind ausschließlich ein Stresstest.

| Konto | Netto 7 bp | Netto 14 bp | Einstieg +5 min | Ausstieg +1 min | +2 min | +5 min |
|---|---:|---:|---:|---:|---:|---:|
| Control | 650,83 | 484,43 | −32,53 | +14,08 | +24,44 | −27,18 |
| OI | 1.013,42 | 854,95 | −48,61 | +25,21 | +12,68 | −45,46 |
| Adaptive | 1.050,22 | 889,02 | −45,02 | −4,10 | −16,86 | −87,38 |

## M19.99 · Zeitgleiche Referenz

Die Funktion algoobserver v3 rechnet intern jedes aufgezeichnete Signal mit dem Konto und der UTC-Signalzeit als Schlüssel nach. Dafür nutzt sie abgeschlossene OKX-Minutenkerzen, Binance-OI fünf Minuten vor dem jeweiligen Entscheidungszeitpunkt und abgerechnetes OKX-Funding. Gleiche Signalgrundlage. Ausgefallene Signalquellen können so nicht rekonstruiert werden. Die Referenz verwendet den Open bei +5 Minuten, eigene Ausstiegsentscheidungen, höchstens einen Platz, anteilige ALGO-Mengen und 7 bp je Seite einschließlich Slippage. Die Paperkonten verwenden die beobachtete Tiefe und zahlen 7 bp zusätzlich. Fehlende Referenzen unterbrechen die betroffene Vergleichskette, weil dadurch die Kontogröße unbestimmt ist. Bei leerer Ausstiegskerze höchstens sechs weitere Minuten im bereits abgeschlossenen Fenster prüfen.

sample.comparison weist pro Konto die Zahl abgeschlossener Paare und Paper minus Referenz aus. Mengen-, Einstiegs-, Ausstiegs-, Gebühren- und Fundingeffekte summieren sich zur Differenz. Ein anderer Ausstiegshorizont wird markiert. Dann enthält der Preiseffekt auch die geänderte Haltedauer. Ohne Paar bleibt die Differenz unbekannt. Proben und Rechnung bleiben privat.

## M19.100 · Beurteilung

Die identische Entscheidungslogik reproduziert 369 historische Entscheidungen und die Kontosummen. Allein die Kontraktgröße mit Gebührenreserve verändert das historische Netto um −0,95 / −1,86 / −1,86 USDT. Die Verzögerung von fünf Minuten beim Verkauf wirkt im Test deutlich stärker. Adaptive liefert das höchste historische Netto. OI hat den geringsten Drawdown (15,23 %) und den stärksten Rest nach Ausschluss der fünf besten Wochen (+305,67 USDT).

2026 allein führt Control mit +140,54 vor Adaptive mit +138,94 und OI mit +105,05 USDT. Ohne die fünf besten Wochen des Jahres liegen alle drei im Minus (−29,32 / −18,51 / −57,64 USDT in derselben Reihenfolge). Das rechtfertigt keine neue Gewichtung. Priorität haben vollständig gemessene Ausstiege und die Unterscheidung zwischen Preisverzögerung und unterschiedlicher Regelentscheidung.

## Reproduktion

Unter Python 3.14 mit den eingefrorenen M19.78-Dateien und den lokalen Minuten- und Fundingarchiven ausführen. Die Archive sind keine Bestandteile dieses PRs. Als Eingabe dient die M19-Forschungsreihe aus [PR #2649](https://github.com/Achi1984/meridian/pull/2649).

    python -m unittest -v
    python history.py /path/scripts/m198 /tmp/m194/ALGO_bars.json /tmp/m195/paths
    python validate.py /path/scripts/m198 /tmp/m194/ALGO_bars.json /tmp/m195/paths

Das isolierte Funktionspaket enthält main.py, audit.py, capture.py, execution.py, feeds.py, .neon/function.json und neon_functions 0.1.0. Vor dem Jahreswechsel greift die Sperre vor jedem neuen Datenzugriff. Bestehende Trigger und Writer bleiben unverändert.
