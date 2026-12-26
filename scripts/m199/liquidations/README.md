# M19.85 · ALGO-Liquidationen bis zur Verlängerungsentscheidung

**Keine zusätzliche Handelsbedingung.** Die archivierten Binance-Futures-Liquidationen decken vier der 123 Signalzeitfenster ab. Keines betrifft eine der 26 tatsächlichen Verlängerungen von M19.64. Ein möglicher Zusammenhang mit deren Gewinnen lässt sich aus diesen Meldungen nicht prüfen. Fehlende Beobachtungen bleiben in der [Einzelauswertung](evidence.csv) leer.

## Beobachtete Liquidationsmeldungen

| Signalzeit UTC | Kauf | Verkauf | OI-Änderung |
|---|---:|---:|---:|
| 01.05.2022 02:30 | 5 | 1 | −0,73 % |
| 01.04.2026 06:45 | 14 | 26 | −2,43 % |
| 01.09.2026 04:15 | 4 | 5 | −0,20 % |
| 01.12.2026 01:30 | 4 | 1 | +0,39 % |

[Öffentliche Tardis-Tagesdateien und Prüfsummen](../../m194/context/samples.csv) vom jeweiligen Monatsersten. Anders als in M19.32 zählen hier die vier Stunden ab Signal. Ereigniszeit im Fenster und lokale Empfangszeit strikt vor dessen Ende sind erforderlich. Kaufseitige Liquidationen sind mit erzwungenen Short-Eindeckungen vereinbar. Die Meldungen können unvollständig sein. Häufigkeiten messen weder alle betroffenen Positionen noch deren Geldwert. Freiwillige Eindeckungen sind nicht erkennbar.

## Preis, Volumen und offene Kontrakte

Für alle 123 Signale wurden 16 vollständige Binance-Perpetual-Viertelstunden ab Signal ausgewertet. Das Gesamtvolumen in USDT geteilt durch das Gesamtvolumen in ALGO ergibt den volumengewichteten Durchschnittspreis (VWAP). Die [OI-Änderung](../../m198/OI.md) endet fünf Minuten vor der Entscheidung. Historische Empfangszeiten der Kerzen und OI-Daten sind unbekannt.

- **Expansion** umfasst 18 Signale. Der Schluss liegt über dem ersten Open und dem VWAP. Aggressive Käufer stellen mehr als die Hälfte des ALGO-Volumens und die Zahl offener Kontrakte steigt. Ein Nettoaufbau von Positionen ist plausibel. Jeder Kontrakt hat eine Long- und eine Short-Seite.
- **Kontraktion** umfasst 14 Signale mit der gleichen Preis- und Volumenbedingung, aber fallender Kontraktzahl. Short-Eindeckungen sind möglich. Nur am 01.05.2022 liegen dazu beobachtete Liquidationen vor. Die fünf Kaufmeldungen erklären die gesamte Bewegung nicht.
- **Übrige** umfasst die 91 verbleibenden Fälle einschließlich stagnierender Kontraktzahl. Von den vier archivierten Liquidationsfenstern liegen drei in dieser Gruppe.

[Gruppenbeiträge](summary.csv) für die [26 ursprünglichen Verlängerungen](../../m198/extensions.csv). Die Differenz bewertet acht gegenüber vier Stunden nach Kosten auf identischen Einstiegen und Einsätzen. Die 14 Verlängerungen mit Expansion brachten neun Verbesserungen und zusammen +284,17 USDT. Nach Abzug der drei größten positiven Beiträge blieben +51,10 USDT. 2026 waren beide Fälle negativ und summierten sich auf −41,44 USDT. Die übrigen zwölf Verlängerungen brachten fünf Verbesserungen und +11,05 USDT. Wegen der steigenden OI-Pflicht von M19.64 konnte keine Kontraktion zur Verlängerung führen. Rückblickende Gruppenanalyse, keine Modelländerung und kein neues Konto.

## Offline-Reproduktion

Aus diesem Ordner mit den historischen Caches aus M19.29 und M19.32 vor dem Wiener Jahreswechsel. Die Auswertung nutzt weder eine Börsenverbindung noch laufende Konten.

```sh
python -B -m unittest -q
python -B diagnose.py /tmp/m194/cache /tmp/m194ctx /tmp/m199liq
for f in evidence summary; do cmp "$f.csv" "/tmp/m199liq/$f.csv" || exit 1; done
```
