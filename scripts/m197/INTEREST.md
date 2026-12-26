# M19.64 · Offene Kontrakte und Funding

Alle 123 Signale enthalten beide Messungen. Bei 57 stieg die Zahl offener Kontrakte, bei 53 war die letzte bekannte Fundingrate null oder negativ. Die Gruppen können sich überschneiden. Der Anstieg offener Kontrakte allein zeigt keine Handelsrichtung an.

- Binance ALGOUSDT Perpetual, 111 UTC-Tagesarchive mit SHA-256-Prüfung. Das Verhältnis der Kontraktmengen fünf Minuten vor der Verlängerungsentscheidung und fünf Minuten vor Signalbeginn minus eins misst die Änderung über vier Stunden. Für beide Messungen bleibt derselbe Puffer wie in [M19.31](../m194/context/README.md). Historische Empfangszeiten sind unbekannt. Fehlende Messungen würden die Rechnung abbrechen.
- OKX ALGO-USDT-SWAP, letzte vor der Entscheidung abgerechnete Rate. Vor 2024 werden die [ursprünglichen Zeitstempel](../m194/okx/README.md) berücksichtigt. Ab 2024 rechnen wir konservativ eine Minute zum nominalen Termin hinzu. Die [festgestellten Abweichungen](../m193/okx/README.md) bis sieben Sekunden liegen innerhalb des Puffers. Die Entscheidungen liegen im Viertelstundenraster. Genau gleichzeitige Fundingtermine bleiben ausgeschlossen. Der Filter ändert die Kostenbuchung im Vergleichskonto nicht.

Zur Reproduktion mit den M19.29-Daten vor 2027 aus diesem Verzeichnis starten. Das Skript ergänzt fehlende Binance-Tage unter /tmp/m194ctx. Die Auswertung selbst liest den Cache ohne Netzaufruf.

```sh
python -B interest.py
python -B -m unittest test_interest -q
```
