# V12.85–87 · Acht Stunden pro Position

Ab 21.12.2026 13:30 Uhr Wien werden ausschließlich bestätigte Viertelstunden von OKX ausgewertet. Das Signal der bestehenden Reversal-Reihe wird am nächsten simulierten Eröffnungskurs umgesetzt. Die erste mögliche Buchung ist nach Abschluss der Viertelstunde ab 13:30 sichtbar. Alle vier Konten sind Simulationen ohne Börsenschlüssel oder Orders.

| Konto | Typ | Eigenes Startguthaben |
|---|---|---:|
| [ENA](https://github.com/Achi1984/meridian/tree/v12-ena-480) | Paperbot | 1.000 USDT |
| [LTC](https://github.com/Achi1984/meridian/tree/v12-ltc-480) | Paperbot | 1.000 USDT |
| [ICP](https://github.com/Achi1984/meridian/tree/v12-icp-480) | Vorwärtstest | 1.000 USDT |
| [ETC](https://github.com/Achi1984/meridian/tree/v12-etc-480) | Vorwärtstest | 1.000 USDT |

Jedes Konto hält höchstens eine Long-Position für 32 Kerzen ohne vorzeitigen Stop. Nominalwert höchstens 1.000 USDT und höchstens das verfügbare Guthaben. Gebühren und Slippage zusammen 0,07 % pro Seite. Funding wird zu tatsächlichen Raten mit dem Kerzeneröffnungskurs angenähert, nach dem Einstieg bis einschließlich des Ausstiegs. Stress verdoppelt die Handelskosten bei gleichem Funding.

Der letzte Stand steht in state.json, neue Ereignisse unter events. Nach 96 Kerzen folgt je Einstieg ein comparison-Ereignis mit 240, 480, 720, 1.440 Minuten und Trendregel in tatsächlicher simulierter Größe. Diese Vergleichspositionen können sich überschneiden und haben keinen Einfluss auf das Konto. Bei Fehler bleibt paired leer und research_error nennt die Fehlerklasse. Beim Neustart prüft der Lauf die letzten 97 Kerzen samt Funding. Bei Abweichungen bleibt der gespeicherte Stand unverändert. STOP im jeweiligen Kontozweig blockiert die Veröffentlichung.

[Vergleich mit identischen Einstiegen](../lab90/RESULTS.md) · [Überwachung und Wiederanlauf](../monitor84/README.md)
