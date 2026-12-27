# ECO06–10 · Offline-Ausführungsprüfung vom 27.12.2026

**Gesperrt.** 36 Modellabschlüsse, kein vollständig belegtes ausführbares Kurspaar. Wirtschaftlicher Nettowert zu erreichbaren Preisen unbekannt. [Betriebsstand ECO01–05](../eco01-05/README.md) und [Auftrag](https://github.com/Achi1984/meridian/issues/3031#issuecomment-8129334129). Dezember ausschließlich als Betriebsbeleg. Keine neuen historischen Strategieläufe. M19.183, alle Bots, Zeitpläne und STATUS unverändert. Keine Freigabe für 2027, Demo oder Echtgeld.

## ECO06 · Was wurde wann erfasst?

[evidence.py](evidence.py) prüft 37 gebundene ALGO-Journaldateien, 35 Laufzeiten, die dazugehörigen Beleglisten und das WLD-Journal. Die frühere Journalprüfung benutzt SHA-256 nach Entfernen abschließender Leerzeichen und Zeilenumbrüche. Ausgaben je Abschluss enthalten die Modellzeit, den separaten Belegzeitpunkt, Differenzen sowie Verweise auf die Ein- und Ausstiegsjobs. Fehlende Geld- und Briefkurse, Tiefe und ausführbares Netto bleiben leer. Der Prüfer ist nur für diese fixierten Eingaben geeignet. Keine Beobachtungsfunktion im Betrieb.

| Modell | N | Einstieg, Median min | Ausstieg, Median min |
|---|---:|---:|---:|
| ALGO 60 | 6 | 22,71 | 22,20 |
| ALGO 120 | 5 | 26,91 | 27,00 |
| ALGO 240 | 4 | 25,70 | 26,08 |
| ALGO 480 | 3 | 18,67 | 19,53 |
| WLD | 18 | 14,04 | 14,13 |

ALGO misst die Zeit bis zur protokollierten Simulationsbefehlszeile je Modellbuchung. Bei WLD zählt am Einstieg der Signalempfang und am Ausstieg die Zeit vom Ende der 30-Minuten-Kerze bis zum Empfang dieser Kerze. Die Differenzen erlauben keine Aussage über Brokerlatenz oder Verlusthöhe. Bei allen 18 WLD-Einstiegen war das Signal später bekannt als der angesetzte Kurszeitpunkt. Am 16.12. um 16:30 UTC lag der modellierte Stop in derselben Kerze. Das Signal wurde um 16:42:24,662 UTC erfasst. Der Zeitpunkt der Stopberührung ist unbekannt. Die separate ALGO-Beobachtung aus dem vorhandenen M19.79–88-Stand begann am 26.12. um 19:21 UTC und damit nach dem letzten geprüften ALGO-Einstieg um 15:45 UTC. Ein späterer Einzelkurs schließt die Lücke nicht.

## ECO07 und ECO08 · Getrennte Rechenprobe

[depth.py](depth.py) nimmt ausschließlich künstliche Symbole und Zeitpunkte am 01.01.2000 UTC. Ereignis, Publikation, Empfang, Speicherung, Entscheidung und hypothetische Ankunft müssen geordnet sein. Der vollständige Testbuchstand muss zur Entscheidung vorliegen. Symbol, erwartete Sequenz, beide Seiten, Sortierung, Tick- und Lotgrößen in ganzzahligen Testeinheiten werden geprüft. Die 500 ms sind eine künstliche Testgrenze. Ein realer lückenloser Sequenzverlauf ist damit nicht bewiesen.

Kauf über aufsteigende Briefkurse, Verkauf über fallende Geldkurse. Unabhängiger Vergleich jeder gefüllten Menge, jedes Nominals und jeder Gebühr über [kumulierte Tiefenintervalle](oracle.py). Bei unzureichender Tiefe bleibt der Durchschnittskurs für die Gesamtmenge unbekannt. Keine Ergänzung zum letzten Kurs. Die Nettoabweichung ist der Wert des künstlichen Buchpaars abzüglich des vorgegebenen Modellnettos. Gebühren und signierter Fundingfluss jeweils einmal. Halber Spread und Tiefenkosten werden innerhalb der Preisbewegung ausgewiesen. Keine zweite Belastung. Es gibt keine Annahme über reale Queue-Position, Stornierungen oder Liquidität nach dem Buchzeitpunkt.

## ECO09 · Exposition

Die 18 ALGO-Einstiege umfassen sechs unterschiedliche Zeitpunkte. Mindestens zwei ALGO-Positionen überlappten sich insgesamt 885 Minuten. Am 22.12. um 09:30 UTC lagen vier virtuelle Longs zu je 1.000 USDT und ein WLD-Long zu 100 USDT vor. 4.100 USDT ist die Summe der Einstiegsnominale und keine Marginvorgabe. Getrennte Testkonten. ALGO-Intervalle schließen den Ausstiegszeitpunkt aus. WLD zählt konservativ bis zum Ende der Ausstiegskerze. [Zweite Implementierung](crosscheck.py) zählt bei jedem Einstieg die aktiven Intervalle direkt und bestätigt Höchstzahl und ALGO-Nominal. Keine Ableitung statistischer Unabhängigkeit oder langfristiger Korrelation.

## ECO10 · Entscheidung

[gates.py](gates.py) liefert bei jedem fehlenden Nachweis BLOCKED. Auch der vollständige künstliche Fall bleibt REVIEW_ONLY und LOCKED. Voraussetzungen sind dokumentierter Signalempfang vor dem angesetzten Ausführungspreis, zeitlich passender Ausstieg, vollständige Buchpaare und Menge, bestätigte Kosten, nachgewiesenes gemeinsames Risikobudget und unabhängige Reproduktion. Der fixierte Datensatz hat keine solchen Buchpaare. Eine Wiederholung der Modellrechnung ersetzt diesen Nachweis nicht. Keine neue Prozentgrenze. Positive Ergebnisse und Überlegenheit gegenüber der vorab festgelegten passiven Alternative auch bei doppelten Kosten, getrennte Zeiträume, Versuchskorrektur, unabhängige Rechnung und eingefrorene Vorwärtsprüfung bleiben erforderlich. Christoph entscheidet separat. Keine automatische Aktivierung.

## Reproduktion

Python ab 3.11, nur Standardbibliothek. In diesem Verzeichnis arbeiten. Die ersten beiden Befehle sind ohne private Eingaben möglich. Für die weiteren Befehle enthält das private Paket die Ordner input und src aus ECO01–05. Ohne diese Belege wird kein Ergebnis erzeugt.

```sh
sha256sum -c SHA256SUMS
python3 -B -m unittest -q
python3 -B crosscheck.py ../input ../src
python3 -B evidence.py ../input ../src > Zeitbelege.csv
python3 -B report.py ../input ../src > Bericht.html
```

15 lokale Tests einschließlich 1.000 erzeugter Buchfälle. [Optionale Gegenprobe](references.py) mit den vorhandenen lokalen Quelldateien aus [Claude #2659](https://github.com/Achi1984/meridian/pull/2659) und [Copilot 6ecd6b0](https://github.com/Achi1984/meridian/blob/6ecd6b0c057bbfd9f7313a0bb8aab90089de834c/docs/copilot-review-183/ledger.py). Aufruf über python3 -B references.py PFAD_COST_DECOMPOSITION_PY PFAD_LEDGER_PY. Nur die beiden hashgebundenen Originalmodule verwenden. 15 künstliche Long-Rundläufe stimmten in der Nettoabrechnung mit beiden überein. Claude prüft zusätzlich die Kosten gegenüber der Buchmitte. Keine externe Abnahme der neuen Software. Keine externen Agentenläufe ohne belegte Kostenfreiheit.
