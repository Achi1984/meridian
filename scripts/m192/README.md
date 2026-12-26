# M19.11–18 · Woran der positive Jahresabschluss hängt

**Keine neue Handelsfreigabe.** Alle drei Modelle verloren in den ersten 305 Tagen und gewannen in den letzten 60. Nur ALGO beendete das Gesamtjahr im Plus. Keiner der fünf vorab festgelegten Filter erzielte nach Entfernung der drei größten Gewinne bei einem der drei Coins einen positiven Jahreswert. Die Periode war bereits aus früherer Forschung bekannt.

[Plan #2611](https://github.com/Achi1984/meridian/issues/2611) · [66 Kontopfade](outcomes.csv) · [Beiträge](contributions.csv) · [Eingaben](inputs.csv)

## M19.11–12 · Einzelkonten und Marktbedingungen

21.12.2025 bis 20.12.2026 UTC, 1.000 USDT je Modell, OKX-Perpetuals. [ETH und ENA](okx/README.md) und [ALGO](../m19/okx/README.md) mit 35.040 Viertelstunden je Markt. Die Modellrechnung verwendet die historischen Fundingtermine einschließlich des Taktwechsels bei ENA.

| Coin | Trades | Erste 305 Tage | Letzte 60 Tage | Netto gesamt | Max. Rückgang | Doppelte Kosten | Ohne beste 5 Wochen bei einfachen Kosten |
|---|---:|---:|---:|---:|---:|---:|---:|
| ALGO | 180 | −290,53 | +562,40 | +271,87 | 39,26 % | +4,36 | −304,06 |
| ETH | 81 | −246,63 | +98,37 | −148,25 | 29,38 % | −239,78 | −296,93 |
| ENA | 300 | −287,22 | +185,21 | −102,01 | 51,66 % | −410,54 | −742,79 |

[Zerlegung](parts.csv) · [Merkmale vor dem Einstieg](diagnostics.csv)

Bei ALGO stieg die Trefferquote von 51/143 auf 26/37. Der durchschnittliche Gewinn eines Gewinners wuchs von 15,47 auf 31,30 USDT. Der mittlere Verlust stieg ebenfalls von 11,74 auf 22,86 USDT. Der Median aller Trades wechselte von −3,80 auf +7,33 USDT. Die letzten 60 Tage blieben isoliert ohne ihre drei besten Gewinne bei +232,21 USDT. Über das ganze Jahr führt dieselbe Streichung dennoch zu −58,32 USDT. Der Erwartungswert pro eingesetztem Nominal wechselte im Stichprobenmittel von −21,30 auf +172,38 Basispunkte.

Als Einzelregeln wurden positiver 24h- oder 7d-Trend, erhöhte 24h-Varianz gegenüber dem Mittel der sieben vorherigen Tage, letzte zuvor bekannte positive Fundingrate und mindestens dreifaches Volumen getestet. Nur abgeschlossene Kerzen zählen. Fehlender Vorlauf schließt einen Einstieg aus. Jeder Filter erhält einen eigenen Kontopfad mit Neubelegung. Die Gruppen in diagnostics.csv beschreiben dagegen die bereits gebuchten Basisgeschäfte.

Die Volatilitätsregel erzielte bei ALGO +329,59 USDT mit 27,90 % Rückgang. Sie verlor in den ersten 305 Tagen 153,91 USDT und lag im Jahr ohne die drei größten Gewinne bei −30,34 USDT. Bei ETH und ENA waren es bereits vor dieser Streichung −166,35 und −231,75 USDT. Positives Funding vor dem ALGO-Einstieg wurde seltener (106/143 gegenüber 8/37). Beide Fundinggruppen drehten ins Plus. Das erklärt den Wechsel zeitlich, eine verlässliche Vorhersage ist daraus nicht ableitbar.

## M19.13–14 · Austausch des Volumens

Handelspreise und Funding bleiben auf OKX. Nur das Volumen für die Signalentscheidung wechselt. [Vorlauf und Quellen](volume/README.md)

| Netto USDT | OKX Perpetual | Binance Spot | Binance Perpetual |
|---|---:|---:|---:|
| ALGO | +271,87 | +311,54 | −55,39 |
| ETH | −148,25 | −82,84 | −92,30 |
| ENA | −102,01 | −98,55 | −78,46 |

Bei ETH folgte auf hohes Binance-Perpetual-Volumen in 33,94 % der Fälle ein hohes OKX-Volumen in der nächsten Viertelstunde, gegenüber 15,83 % bei normalem Binance-Volumen. Bedingung war ein aktuell normales OKX-Volumen. Umgekehrt betrug der Abstand ebenfalls 17,42 Prozentpunkte. Ein gemeinsamer Aktivitätsschub ist plausibel. Für ein Richtungssignal fehlen Preisnachweise.

## M19.15–16 und M19.18 · Gemeinsame 1.000 USDT

| Obergrenze je Coin | Fix 4h netto | Max. Rückgang | Fix bei doppelten Kosten | Fix ohne drei größte Gewinne | Dynamisch netto |
|---|---:|---:|---:|---:|---:|
| 1.000 | −47,81 | 64,88 % | −466,33 | −304,86 | −533,57 |
| 500 | +137,32 | 49,30 % | −238,16 | −45,19 | −256,80 |
| 333,33 | +77,68 | 38,65 % | −188,26 | −44,00 | −117,80 |

Bei 500 USDT trug ALGO +157,47, ETH −30,26 und ENA +10,12 USDT bei. Ohne das engere Limit lag ENA bei −208,84 USDT. Die Zahl der mangels Kapital ausgelassenen freien Einstiege fiel von 128 auf 14. Das Limit verändert also auch die Auswahl. Das getestete Nachziehen ab +2 % Schlussgewinn und 1 % Abstand zum höchsten Schlusskurs verschlechterte alle drei Portfolios. Verkauf am nächsten Open, spätestens zur fixen Frist. Die frei werdenden Plätze dürfen sofort neu belegt werden.

## Modell und Grenzen

MQ11 unverändert aus [M19.08](../m19/README.md). Long zum nächsten Open, maximal eine Position je Coin. Funding nach Einstieg bis einschließlich Ausstieg zum Open angenähert. Gebühren mit Slippage 7 oder 14 Basispunkte je Seite. Nach Ausstiegen erhalten gleichzeitige neue Signale gleiche Anteile des freien realisierten Kapitals bis zur festen Obergrenze. Bestehende Einstiegsnominale, gezahlte Gebühren und aufgelaufenes Funding mindern die verfügbaren Mittel. Für neue Positionen wird wie im Basismodell keine separate Gebührenreserve gebildet. Keine Aufstockung über die Obergrenze bei Gewinn. Die Drittelgrenze bezieht sich auf das Startkapital. Kein Hebelfaktor, keine Rundung auf Börsenlose und keine Prüfung der historischen Markttiefe. Drawdown auf Viertelstunden-Opens, keine Intrabar-Tiefs. Positive Spitzenergebnisse werden nachträglich ohne Neubelegung entfernt, je Einstiegswoche nach ISO in UTC bzw. je Trade. Alle Geldbeträge in USDT. Die Vergleiche sind deskriptiv.

## M19.17 und Gegenprüfung

[Scanner und Osiris](ops/README.md) bleiben vom Betrieb getrennt. 949 aktuelle Spotpreise, davon 42 mit den hier geforderten verifizierten OKX-Fenstern. Keine Bestätigung eines automatischen Osiris-Neustarts. Die Korrektur der Wiener Sperrzeit in #2610 wurde nicht ausgerollt.

Claude lieferte die Ausstiegsreferenz über [#2612](https://github.com/Achi1984/meridian/issues/2612), [Lauf](https://github.com/Achi1984/meridian/actions/runs/51977198697), Artefakt 17923820864. 2.370 Ein- und Ausstiegspaare der Einzelkonten stimmten überein. Alle 14.754 Journalbuchungen wurden gegen die Gebühren- und Fundingreferenz #2609 abgeglichen. Die Zahlen enthalten überlappende Varianten. Die Gegenprüfung umfasst weder die unabhängige Beschaffung der Marktdaten noch die vollständige Kapitalvergabe. 19 lokale Tests und 7 Tests der Ausstiegsreferenz bestanden.

## Reproduktion

Python 3.12 vor dem 01.01.2027 in Wien. Die drei Quellenordner beschreiben den Abruf. ALGO als ALGO.json zusammen mit ETH.json, ENA.json und den sechs Volumenreihen in /tmp/m192 ablegen. Die Referenzen #2609 und #2612 separat unter /tmp/ref/scripts bereitstellen. Aufruf aus scripts/m192.

```sh
python study.py /tmp/m192 /tmp/m192out
python attribution.py /tmp/m192out/journal.csv /tmp/m192 /tmp/m192out/parts.csv
python contributions.py /tmp/m192 /tmp/m192out
PYTHONPATH=/tmp/ref python check.py /tmp/m192 /tmp/m192out
python -B -m unittest -q
(cd ops && python -B -m unittest -q)
(cd volume && python -B -m unittest -q)
```
