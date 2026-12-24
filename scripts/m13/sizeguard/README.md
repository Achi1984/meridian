# Größenwächter für die cubrik-Demo

Punkt G aus [#2358](https://github.com/Achi1984/meridian/issues/2358), freigegeben von Christoph am 24.12.2026. Meldet nur. Kein Netzwerkzugriff, keine Orders, keine Änderung an Agents.

| Agent | Prüfung | Grenze |
|---|---|---|
| Aurum | Ursprüngliches Nominal je Einstieg, Teilverkäufe eingerechnet | 40.000 USD und 40 % des Kontostands ([#2250](https://github.com/Achi1984/meridian/issues/2250)) |
| Aurum | Neuer Einstieg, während ein anderer noch offen war, auch wenn beide inzwischen geschlossen sind | Kein Aufstocken |
| D2 | Verlust vom Einstieg bis zum Stop | 0,6 % des Kontostands, 10 % Toleranz |

MT prüft der bestehende Soll-Ist-Wächter bereits gegen die Zieltabelle. Einstiege vor der Regel vom 23.12.2026, 20:53 UTC, sind nur ein Hinweis.

**Grenzen**
- Noch nicht aktiv. Vorgesehen ist ein Lauf täglich um 05:07 Wien. Eine zu große Position fällt daher bis zu einem Tag später auf. Er ist keine Brokersperre.
- Der Kontostand stammt vom Prüfzeitpunkt, nicht vom Einstieg. Deshalb 2 % Toleranz bei der 40-%-Grenze. Die 40.000 USD gelten ohne Toleranz.
- Nach dem Nachziehen des Stops misst die D2-Prüfung den aktuellen Stop. D2 verschiebt Stops laut Regel nicht.
- Bereits geschlossene D2-Trades enthalten in der Historie keinen Stop und werden nicht geprüft.

`python -m unittest discover -s scripts/m13/sizeguard`
