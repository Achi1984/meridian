# M23.51–100 · Wann lohnt sich längeres Halten?

**24 Stunden bleiben Referenz. Keine Freigabe.** Nach [Prüfplan #3015](https://github.com/Achi1984/meridian/issues/3015) erreicht keine der fünf Alternativen in allen Reihen die geforderte Robustheit. Keine Parametersuche, kein Botzugriff, kein Jahr 2027.

## 51–70 · Gewinner halten

OKX 2024 bis einschließlich November 2026, 1.000 USDT Start, 100 USDT je Einstieg, ohne Hebel, 7 Basispunkte je Seite plus Funding. Nettosummen in USDT. Der Dreiplatzvergleich enthält zusätzlich 78 ALGO-Signale mit unverändertem Ausstieg aus #3009.

| Regel | Rotation allein, 1 Platz | Rotation und ALGO, 3 Plätze |
|---|---:|---:|
| 24 h | 202,57 | 280,85 |
| Gewinner bis 48 h | 173,72 | 312,72 |
| Gewinner bis 72 h | 286,58 | 394,01 |
| Dynamisch | 120,06 | 263,53 |
| Schwäche nach 4 h | 85,23 | 163,52 |
| Schwäche und dynamisch | 42,78 | 191,99 |

106 von 175 Signalen waren nach 24 Stunden netto positiv. Bei isolierter Verlängerung bis Stunde 72 verbesserten sich 53, während 32 den Gewinn vollständig abgaben. Die dynamische Regel hielt nur 12 über die erste Prüfung hinaus und keines bis Stunde 72. Sie verlangt alle vier Stunden positiven Nettowert, steigenden Kurs und mindestens gleiches Volumen gegenüber dem vorigen Vierstundenblock. Nur abgeschlossene Volumenbalken zählen. Entscheidungen wirken erst am nächsten Viertelstundenbeginn, feste Endtermine direkt. Das gilt auch beim Verwerfen einer Verlängerung.

## 71–90 · Frühe Merkmale und Ausstieg

[Gewinneranalyse](winners71.md) mit rückblickender Gruppierung. Vier der fünf größten OKX-Gewinner lagen nach vier Stunden vorn, ebenso 101 andere Signale. Kein neuer Filter. Bei den 70 schwachen Einstiegen verschlechterte ein Verkauf nach 4 h 15 min die Summe um 117,34 USDT. In der früheren Binance-Reihe verbesserte er sie um 14,53 USDT.

## 91–100 · Konkurrenz und Risiko

Bei einem Platz brachten die 100 gemeinsam ausgeführten OKX-Trades mit der 72-h-Regel 231,94 USDT zusätzlich. 75 verpasste Einstiege hätten nach 24 h zusammen 147,93 eingebracht. Davon entfielen 19 mit 34,72 auf die Wartezeit bis zur Ausführung nach abgelehnter Verlängerung. Das ist eine Zuordnung zur Referenz, keine Simulation einer alternativen Ausführungszeit. Der maximale Rückgang auf Viertelstundenbasis stieg von 3,51 auf 3,91 %.

Bei drei Plätzen stieg der Nettogewinn bei doppelten Kosten von 245,77 auf 366,43. Bei einfachen Kosten ohne die fünf besten Trades sank er von 181,01 auf 178,99. Ohne die fünf besten Verkaufswochen stieg er von 126,46 auf 139,59. Das 99-%-Intervall der wöchentlichen Differenz reicht von −0,62 bis +2,73 USDT. Auf Binance 2022–23 erreichte die 72-h-Regel mit ALGO +66,04, ohne die fünf besten Trades −115,84. Die frühere Reihe ist besonders abhängig von Einzelereignissen.

[Konten](accounts.csv) enthalten je Zeile den Vergleich zur gleichen Basis. Verkauf vor Kauf, Rotation vor ALGO, keine Doppelbelegung je Symbol, keine Warteschlange. 100,14 je Trade reserviert. Kein Ausfall wegen fehlenden Bargelds. dd_closed erfasst nur realisierte Ergebnisse, dd15 nur die Rotation mit einem Platz. Beim gemeinsamen Konto fehlen damit zwischenzeitliche Verluste offener Positionen. Gemeinsames Modell ohne Börsentransfers. 10.000 zyklische Stichproben mit Vierwochenblöcken und Seed 2351, Nullwochen inklusive. Differenzen nach ursprünglicher Verkaufswoche, Wochenstress nach tatsächlichem Ausstieg. passed ist nur eine lokale notwendige Bedingung.

[Einzelsignale](isolated.csv) können sich überschneiden. early und Binance sind eigenständige Binance-Reihen für die frühe und spätere Periode. reprice bewertet die späteren OKX-Signale mit Binance-Kursen. Kostenstufen und Börsen sind keine unabhängigen Wiederholungen. [Lücken](edges.csv) betreffen drei XRP-Einstiege mehrfach, ohne modellierte Ausführung im Nullvolumenbalken. Diese Balken zählen mit Volumen null, die Risikoreihe überspringt dort die Bewertung. Alle 72-h-Fenster enden innerhalb der jeweiligen Stichprobe.

## Reproduktion

Wie in #3014 absolute Pfade OLD (M19-Module), DATA (Archiv) und INPUT (input.json aus #2934) exportieren. Mit Python 3.10+, NumPy und pandas im Modulordner ausführen.

```sh
sha256sum -c SHA256SUMS
bash reproduce.sh
```

[Claude #3016](https://github.com/Achi1984/meridian/actions/runs/52127582652) prüft 1.342 Ausstiegsentscheidungen, [Copilot #3018](https://github.com/Achi1984/meridian/pull/3018) die Platzvergabe in 96 Läufen. Acht Referenzsummen und Rückgänge stimmen mit #3014 überein. Das Skript erzeugt temporär auch die Einzelabrechnungen und ausgelassenen Einstiege.
