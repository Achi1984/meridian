# QF31–35 · Unabhängige synthetische Grenzfälle

Auftrag [#3294](https://github.com/Achi1984/meridian/issues/3294), Vorabprotokoll
[#3293](https://github.com/Achi1984/meridian/issues/3293#issuecomment-8247723365).
Diese Gegenrechnung verwendet ausschließlich fiktive Zahlen. Sie ist keine
zweite Auswertung der 39 Abschlüsse oder der offenen WLD-Position aus TS61
([ebcc356](https://github.com/Achi1984/meridian/tree/ebcc356fabcc8023e0045d1e49bb78a7d7af654f/research/ts61));
offene Positionen erzeugen hier keine Rendite. Der historische Vergleich und
QF36–40 gehören zum separat reservierten Auftrag #3293. Kein Signal, keine
Ausführung, keine Freigabe und kein unabhängiger Performance-Nachweis.

## Konventionen

Pro Arm ist die Startvarianz 0,01²; je verfügbarem Abschluss gilt
`v = 0,94*v + 0,06*(netto/nominal)²` und `F = min(1, 0,01/sqrt(v))`.
Keine Tages- oder Jahreshochrechnung. Ein Abschluss ist nur bei `exit < einstieg`
und `protokolliert < einstieg` verfügbar; eine Meldung exakt zum Einstieg zählt
nicht. Bei gleichem Zeitstempel wird Nominal zum Modell-Ausgang vor neuen
Anfragen freigegeben. Bei WLD ist der Modell-Ausgang das Ende der
30-Minuten-Ausstiegskerze. Das Limit ist 1.000 USDT brutto ohne Verrechnung;
Richtungen und Konten ändern die Belegung nicht. Bestehende Belegung bleibt,
Anfragen zum gleichen Zeitpunkt teilen die freie Kapazität proportional.
Es gibt keine spätere Aufstockung.

Für den kombinierten Fall wird zuerst `F` auf die Anfrage angewendet, danach das
Limit. Das ist eine explizite Lesart der Referenz, keine bestätigte zusätzliche
Festlegung des Vorabprotokolls. Der zusätzliche Stress zieht ausgewiesene
Gebühren, Slippage und nur positives Funding nochmals vom Basis-Netto ab; er
berechnet `F` **nicht** neu.
Die fiktiven Kosten im Test sind Beträge auf demselben Nominal wie das Netto;
bei verkleinerter Position müssen alle Beträge proportional skaliert werden.

**Offene Festlegung:** Das Protokoll benennt keine Reihenfolge, wenn eine ältere
Meldung nach einer neueren eingeht. Die Referenz verlangt die explizite Wahl von
Melde- oder Abschlussreihenfolge und berechnet jeweils vollständig neu. Bei drei
Abschlüssen `(exit, meldung, rendite) = (1,2,+2%), (2,5,-3%), (3,3,+1%)`
ergibt sich vor Einstieg 4 jeweils `v=0,00011692`. Vor Einstieg 6 ergeben sich
`0,0001639048` nach Meldereihenfolge und `0,0001610248` nach Abschlussreihenfolge.
Dieser Unterschied ist kein Nachweis, welche Variante #3293 verwendet oder
verwenden muss. Gleichzeitige Meldungen werden hier deterministisch nach
Ausgangszeit und Kennung sortiert.

## Handprüfbare Fälle

Ein Verlust von 20 auf 500 ergibt −4 %. Bei Ausgang 2 und Meldung 6 bleibt
`v=0,0001` bis einschließlich Einstieg 6; bei Einstieg 7 ist
`v=0,00019` und `F=0,7254762501`. Ein anderer Arm bleibt unabhängig.

Bei bestehendem Nominal 600 und gleichzeitigen Anfragen 500 und 300:

| Fall | Zuteilung A | Zuteilung B |
|---|---:|---:|
| Original | 500 | 300 |
| EWMA, A mit obigem Faktor | 362,738125 | 300 |
| Limit | 250 | 150 |
| EWMA + Limit | 218,933006 | 181,066994 |

Weitere Fälle prüfen Freigabe am Ausgangszeitpunkt, unveränderte Bestände,
Nullzuteilung bei vollem Limit, keine Aufstockung nach Freigabe, unverändertes
Ergebnis bei umgekehrter Eingabereihenfolge und zusätzlichen Stress bei
positivem beziehungsweise negativem Funding.

## Wiederholung

Python 3, keine Zusatzpakete:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s research/qf31-copilot -p 'test_*.py' -v
```

Die Referenz ist ein Testmodell für die angegebenen gültigen synthetischen
Eingaben, kein allgemeiner Positionsverwalter und nicht an Bots angeschlossen.
Der synthetische Abschlusszeitpunkt muss vor oder gleich der Meldung liegen;
seine Belegungsfreigabe wird unabhängig davon in den Anfragen angegeben.
Freigegeben wird jeweils die ganze synthetische Position; Teilfreigaben werden
nicht modelliert. Nominal- und Kostenbeträge sind `Decimal`-Werte.
