# M22.51–60 · Was belegen die Paperjournale?

Am 27. Dezember 2026 wurden alle 20 Einträge der Gruppe „01 Paper“ und alle fünf der Gruppe „02 Vorwärtstest“ aus dem privaten Inventar mit aktuellen GitHub-Ständen abgeglichen. Der Bestand ist auf diese 25 Quellen begrenzt. Die Zeitstempel der Abrechnungen liegen zwischen 13:15 und 13:45 UTC, bei den beiden Tagesstrategien um 00:00 UTC. Die Dezember-Daten dienen ausschließlich der Betriebskontrolle. Es fließen keine Daten aus 2027 ein.

| Teilbestand | Konten | Abgeschlossene Positionen | Beleg |
|---|---:|---:|---|
| ALGO, ICP, LTC, ENA und ETC | 14 | 32 | Jeweils Einstieg und Ausstieg, Gebühren, Funding und Endsaldo |
| Zwei Portfolios und Maker108 | 3 | 39 | Gesonderte Prüfung in [other51.py](other51.py) |
| MR07 bis MR10 | 4 | 0 | Offene Positionen gesondert bewerten |
| Young und Phase | 4 | 0 | Zustandsdaten ohne abgeschlossene Abrechnung |

## Einzelsignale

Die 32 abgeschlossenen Positionen beruhen auf **zwölf verschiedenen Kombinationen aus Markt und Einstiegszeit**. Ein gemeinsamer Einstieg kann in mehreren Varianten vorkommen. Eine Kombination aus Instrument und Zeitpunkt ist weder ein unabhängiger Versuch noch automatisch ein börslich ausführbarer Abschluss.

Je Zweig koppelt [paper51.py](paper51.py) die Ein- und Ausstiege anhand ihres Einstiegszeitpunkts. Vergleichseinträge der Achtstundenstrategie sind keine eigenen Trades. Der Test prüft Zeitraster, Haltedauer, Überschneidungen, Positionsgröße, beide Gebühren, Bruttoergebnis, vorzeichenbehaftetes Funding, Nettoergebnis und den Endsaldo. Für die beiden älteren Zweige mit dem Suffix „paper“ wird die einstündige Haltedauer über den Ausstiegszeitpunkt geprüft. Alle 32 Abrechnungen stimmen bis auf die Toleranz von 0,00000001 USDT.

Die Journale rechnen sieben Basispunkte je Seite auf den jeweiligen Handelswert. Positives Funding wird abgezogen, negatives gutgeschrieben. Die Stressrechnung verdoppelt nur die Gebühren, berechnet die Stückzahl anhand des verbleibenden Kapitals neu und übernimmt das Funding je Einheit. Sie hält die protokollierten Ein- und Ausstiegspreise fest. Dieses Szenario unterscheidet sich von einer isolierten Verdopplung der Gebühren bei unveränderter Stückzahl.

Echte Kontogebühren, tatsächlich erreichbare Preise, Latenz und unabhängige Funding-Sätze sind mit diesen Journalen allein nicht belegbar. Summen über getrennte Konten mit überlappenden Signalen beschreiben keine Portfoliorendite. Keine nachträgliche Auswahl einer Haltedauer.

## Private Reproduktion

Die 25 Zweige und zugehörigen Commits stehen in PINS. SNAPSHOT enthält pro Zweig einen gleichnamigen Unterordner mit state.json, der Commit-ID als JSON-Zeichenfolge in sha.json sowie den zugehörigen events/*.json bei abgeschlossenen Einzelpositionen. Die Metadatenprüfung vergleicht die angegebene Commit-ID, sie authentifiziert keinen Export. INVENTORY ist die private M21-Bestandstabelle im UTF-8-Format mit Semikolon als Trennzeichen. Der Abgleich verwendet daraus nur Gruppe und Kontoname. Die private Ausgabe enthält Summen je Konto. Keine Journale oder Exporte im Repository ablegen.

```sh
python -m unittest test_paper51
python paper51.py "$SNAPSHOT" "$INVENTORY"
```
