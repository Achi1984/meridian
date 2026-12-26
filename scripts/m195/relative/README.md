# M19.45 · Relative Stärke vor dem ALGO-Long-Signal

**Keinen Zusatzfilter übernehmen.** Keine Teilgruppe war unter 14 Basispunkten je Seite sowohl im älteren Zeitraum als auch nach Abzug der fünf stärksten Wochen der Gesamtperiode positiv. Der geringere Rückgang bei ALGO unter oder auf dem Peer-Median ging mit nur 33 Trades einher. Bei 7 Basispunkten bleiben dort nach Abzug der fünf besten Wochen 7,59 USDT, bei 14 Basispunkten entsteht ein Verlust.

| ALGO relativ zu | Signale | Trades | Netto 7 bp | Netto 14 bp | Ohne beste 5 Wochen bei 14 bp | Max. Rückgang 14 bp |
|---|---:|---:|---:|---:|---:|---:|
| Ungefiltert | 123 | 115 | 572,07 | 406,24 | −149,16 | 23,72 % |
| > BTC | 84 | 77 | 266,58 | 150,25 | −228,44 | 22,26 % |
| ≤ BTC | 39 | 38 | 302,76 | 248,49 | −95,05 | 14,70 % |
| > ETH | 84 | 77 | 390,89 | 278,50 | −198,79 | 20,57 % |
| ≤ ETH | 39 | 38 | 185,57 | 130,26 | −135,91 | 16,78 % |
| > Peer-Median | 90 | 82 | 337,77 | 213,80 | −229,52 | 26,16 % |
| ≤ Peer-Median | 33 | 33 | 233,10 | 186,19 | −29,83 | 10,68 % |

Alle Beträge in USDT. Im jüngeren Teilzeitraum lag ALGO bei 24 Trades unter oder auf dem Peer-Median und erzielte nach Kosten von 14 bp und Abzug der besten fünf Wochen noch 40,74 USDT. Im älteren Teilzeitraum verloren die neun entsprechenden Trades schon vor diesem Abzug 47,76 USDT. Kein Filter führte zu zusätzlichen Einstiegen. Acht Rohsignale fielen in belegte Zeitfenster.

384 geprüfte Archive lieferten je Markt 245 unterschiedliche Zeitpunkte. Der niedrigste vor einem Signal beobachtete 24-Stunden-Umsatz der fünf Peers lag bei 6,57 Mio. USDT für ATOM. Umsatz allein belegt keine ausführbare Orderbuchtiefe.

## Versuchsaufbau

Für jedes der 123 Rohsignale aus M19.39 verwenden wir auf Binance USD-M dieselben beiden abgeschlossenen 15-Minuten-Kerzen aller acht USDT-Kontrakte. Beim geplanten Einstieg t haben sie die Öffnungszeiten t−97×15 min und t−15 min. Die Veränderung der Schlusskurse über genau 24 Stunden steht in Prozent in `signals.csv`. Die erste Kerze nach dem Signal fließt nicht ein. Damit ist der Test unabhängig von den nachfolgenden fünf Minuten. Eine verzögerungsfreie Ausführung am nächsten Open bleibt eine Modellannahme.

Vor Auswertung fixiert wurden BTC und ETH einzeln sowie der Median der fünf Netzwerktoken ADA, ATOM, AVAX, DOT und SOL. Diese feste Auswahl kann Überlebensverzerrungen enthalten. `liquidity.csv` dokumentiert den Umsatz der 96 vorherigen Kerzen je Markt als Kontrolle, ohne nachträgliche Auswahl. Es gibt keine Gewichtung nach Umsatz. Für jedes Vergleichsobjekt prüfen wir ALGO strikt stärker (gt) und schwächer oder gleich (le). Die Klassifikation erfolgt vor der Rundung.

`accounts.csv` simuliert alle Varianten separat ab 1.000 USDT, maximal eine Position über vier Stunden, nominal höchstens 1.000 USDT und höchstens das vorhandene Kapital. Kosten je Seite 7 bzw. 14 Basispunkte plus historisches Funding. Neue Einstiege durch frei gewordene Plätze stehen in added. Die Teilkonten sind deshalb nicht addierbar. Der maximale Rückgang nutzt 15-Minuten-Opens. no3 und no5w ziehen die drei größten positiven Trades bzw. fünf besten positiven ISO-Einstiegswochen in UTC ab, ohne die Konten neu zu berechnen.

Gesamtzeitraum ab 26.02.2022 bis einschließlich 20.12.2026 UTC. Beide Teilzeiträume starten separat mit 100 Kerzen Vorlauf und einem Schnitt am 01.01.2024. Die sechs Basiskonten müssen die Ergebnisse aus M19.29–38 reproduzieren. Die ältere Stichprobe und der jüngere Wiederholungstest sind bereits bekannte Daten. Die drei Vergleiche sind explorativ und keine unabhängigen Bestätigungstests. 2027 bleibt gesperrt.

## Reproduktion

Benötigt werden die M19.29–38-Daten ALGO.json, ALGO_bars.json, ALGO_perp.npz, ALGO_spot.npz und die Binance-ALGO-Archive in cache sowie die 123 JSON-Dateien in one aus der Minutenanalyse. Aus diesem Verzeichnis mit Python und NumPy ausführen.

```sh
python -B -m unittest -q
python -B sources.py /tmp/m195relative /tmp/m194
python -B relative.py /tmp/m195relative /tmp/m194 /tmp/m195relative/replay
```

Der Download ergänzt ausschließlich öffentliche historische Vergleichsdaten. Die Auswertung prüft die M19.29–38-Prüfsummen, die Binance-CHECKSUM je Archiv und den gemeinsamen SHA-256-Wert der sortierten Dateinamen mit ihren Prüfsummen in archive.sha256. Fehlende Messpunkte führen zum Abbruch.
