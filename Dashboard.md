# Meridian · Reversal · 7 Paperbots und 2 Vorwärtstests

**Alle neun Datenstände geprüft. Keine Alarmschwelle erreicht.**

Abruf 21.12. 13:21 CET · Wiener Zeit · Beträge in USDT

| Konto | Status | Daten bis | Equity | Netto | Abschlüsse | Offen | DD | Max. DD | DD seit |
|---|---|---|---:|---:|---:|---|---:|---:|---|
| [ALGO 60 min · V12.49](https://github.com/Achi1984/meridian/blob/v12-algo-paper/state.json) | aktuell | 21.12. 13:15 CET | 1000.00 | +0.00 | 0 | – | 0.00 % | 0.00 % | 21.12. 10:15 CET |
| [ALGO 120 min · V12.61](https://github.com/Achi1984/meridian/blob/v12-algo-120/state.json) | aktuell | 21.12. 13:15 CET | 1000.00 | +0.00 | 0 | – | 0.00 % | 0.00 % | 21.12. 10:15 CET |
| [ALGO 240 min · V12.67](https://github.com/Achi1984/meridian/blob/v12-algo-240/state.json) | aktuell | 21.12. 13:15 CET | 1000.00 | +0.00 | 0 | – | 0.00 % | 0.00 % | 21.12. 10:30 CET |
| [ICP 60 min · V12.55](https://github.com/Achi1984/meridian/blob/v12-icp-paper/state.json) | aktuell | 21.12. 13:15 CET | 1000.00 | +0.00 | 0 | – | 0.00 % | 0.00 % | 21.12. 10:30 CET |
| [ICP 120 min · V12.62](https://github.com/Achi1984/meridian/blob/v12-icp-120/state.json) | aktuell | 21.12. 13:15 CET | 1000.00 | +0.00 | 0 | – | 0.00 % | 0.00 % | 21.12. 10:15 CET |
| [ICP 240 min · V12.68](https://github.com/Achi1984/meridian/blob/v12-icp-240/state.json) | aktuell | 21.12. 13:15 CET | 1000.00 | +0.00 | 0 | – | 0.00 % | 0.00 % | 21.12. 10:30 CET |
| [ENA 240 min · V12.73](https://github.com/Achi1984/meridian/blob/v12-ena-240/state.json) | aktuell | 21.12. 13:15 CET | 1000.00 | +0.00 | 0 | – | 0.00 % | 0.00 % | 21.12. 12:45 CET |
| [ETC 240 min · V12.74](https://github.com/Achi1984/meridian/blob/v12-etc-240/state.json) | aktuell | 21.12. 13:15 CET | 1000.00 | +0.00 | 0 | – | 0.00 % | 0.00 % | 21.12. 12:45 CET |
| [LTC 240 min · V12.74](https://github.com/Achi1984/meridian/blob/v12-ltc-240/state.json) | aktuell | 21.12. 13:15 CET | 1000.00 | +0.00 | 0 | – | 0.00 % | 0.00 % | 21.12. 12:45 CET |

Netto erfasst abgeschlossene Trades nach Kosten und Funding. Equity enthält auch offene Positionen. Daten älter als 60 Minuten sind als veraltet markiert.

Drawdown (DD) misst den Rückgang vom bisherigen Equity-Hoch je Konto ab der ersten gespeicherten Stichprobe. Bewegungen zwischen den Abrufen bleiben unsichtbar. Konten mit unterschiedlichem Start oder Datenstand nur über gemeinsame Zeiträume vergleichen.

## Automatische Überwachung

| Konto | Typ | Letzter abgeschlossener Planlauf |
|---|---|---|
| [algo-paper](https://github.com/Achi1984/meridian/actions/workflows/algo-paper.yml) | Paperbot | OK |
| [algo-120](https://github.com/Achi1984/meridian/actions/workflows/algo-120.yml) | Paperbot | OK |
| [algo-240](https://github.com/Achi1984/meridian/actions/workflows/algo-240.yml) | Paperbot | OK |
| [icp-paper](https://github.com/Achi1984/meridian/actions/workflows/icp-paper.yml) | Paperbot | OK |
| [icp-120](https://github.com/Achi1984/meridian/actions/workflows/icp-120.yml) | Paperbot | OK |
| [icp-240](https://github.com/Achi1984/meridian/actions/workflows/icp-240.yml) | Paperbot | OK |
| [ena-240](https://github.com/Achi1984/meridian/actions/workflows/ena-240.yml) | Paperbot | OK |
| [etc-240](https://github.com/Achi1984/meridian/actions/workflows/etc-240.yml) | Vorwärtstest | OK |
| [ltc-240](https://github.com/Achi1984/meridian/actions/workflows/ltc-240.yml) | Vorwärtstest | OK |

Die Laufanzeige umfasst auch Nebenjobs. Der nächste reguläre Lauf setzt beim letzten gespeicherten Stand fort. Nach zwei erfolglosen Planläufen, unprüfbaren oder über 60 Minuten alten Daten löst die Überwachung Alarm aus. [Fehlerbehebung](https://github.com/Achi1984/meridian/blob/main/scripts/monitor84/README.md)
