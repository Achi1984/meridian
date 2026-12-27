# ECO16–20 · 27.12.2026 · BLOCKED

Betriebsdiagnose, keine Strategieentwicklung mit Dezemberdaten. Kein Zugriff auf 2027, keine Botänderung, M19.183 eingefroren. Grundlage ist [ECO11–15](../eco11-15/README.md). Nur Standardbibliothek ab Python 3.11. Kein Netzwerk, keine Aktivierung. Archivierte Programme liegen privat als Text vor und werden nur als Bytes geprüft.

## ECO16 und 17 · Zeit und Kurse

Die ersten Main-Checkouts aller acht erfolgreichen ALGO-240-Jobs wurden aus GitHub-Logs extrahiert und mit den Job- und Laufnummern sowie Zeitstempeln aus ECO01 abgeglichen. Der spätere Checkout von Kontroll- und Journalbranches ist kein Programmstand. Alle vier Revisionen lieferten dieselben Bytes für [paper.py](https://github.com/Achi1984/meridian/blob/7c1b2280b8822e9b293723b5de4e24404b464f94/scripts/reversal240/paper.py#L145). Die Regel verwendet vorherige Balken. Die Buchung nutzt die Eröffnung des danach abgeschlossenen Balkens. 15 Minuten plus 90 Sekunden sind die strukturelle Mindestzeit bis zur Datenabfrage, keine gemessene Netzwerklatenz. Der Befehlszeitpunkt ist ein Protokollbeleg. Der Rest bis zu diesem Zeitpunkt ist keiner einzelnen Ursache zuordenbar.

Zwei gespeicherte M19.79–88-Marktausschnitte vom 26.12. mit 19:46 und 20:16 UTC sind isolierte Geld- und Briefkurse. Die Zeitabstände werden für jede ALGO-Seite ausgewiesen. Keine Interpolation, keine Spotkurse als Swap-Ersatz, keine rückwirkende Preiszuweisung. Originalquellen der privaten Auszüge sind ledger99.md und live95.json. Keine durchgehende Sequenz oder verfügbare Menge.

[WLD-Referenz](https://github.com/Achi1984/meridian/blob/7c1b2280b8822e9b293723b5de4e24404b464f94/scripts/research/wld_breakout_forward.py#L72) verarbeitet abgeschlossene Kerzen und kennzeichnet Signal- und Balkenempfang getrennt. Keine Attestierung aller historischen WLD-Codeversionen. Kein passendes WLD-Swap-Buch im geprüften Material. Alle 22 vollständigen Ausführungspaare fehlen. Tatsächlicher Gewinn unbekannt.

## ECO18 und 19 · Kosten und Kapital

Stresstest laut ECO13. Rechenbeispiel mit einmaligem Stichprobenergebnis über zwölf Monate, kein Hochrechnen. Die Funktion costs berechnet die jährliche Gewinnschwelle für monatliche Beträge in einer einheitlichen Währung vor Steuern. 5 Hosting und 20 Stundenwert sind Szenarien. KI, Daten und Zeit sind nur bei bestätigtem Nullaufwand kostenfrei. Rechnungen, Steuern, Opportunitätskosten und ausführbare Preise bleiben offen.

Sieben vollständige Git-Blobs und fünf reduzierte Auszüge mit Prüfsummen. Auszüge sind reproduzierbar, die fünf vollständigen Originale liegen nicht bei. 25 zentrale und 40 weitere Zeilen, davon neun mit unbekanntem Positionsstatus. Keine gemeinsame Zeitachse. Mehrfachmeldungen sind keine unabhängigen Trades. Keine gemeinsame Margin schätzen.

## ECO20 · Prüfanfragen zu #3031

* Claude prüft getrennt anhand der acht Originalprotokolle, des WLD-Journals und der Originalquellen die Kausalität aller 44 Seiten. Bei fehlendem Zeitpunkt, Preis oder Volumen keine Bestätigung.
* Copilot berechnet unabhängig ab Rohjournal mit eigenem Code Gebühren, Funding und Stress. Bestandsabgleich inklusive Zeitständen und Doppelzählung, Negativtests für fehlende Belege. Keine Freigabe durch den Ersteller.
* Lokal ist check20.py die separate Gegenrechnung für beide Fokusmodelle. Externe Abnahmen stehen aus. Keine Automatik. Die bisherigen Kriterien zu passivem Vergleich, Teilperioden, Versuchskorrektur und eingefrorener Vorwärtsmessung bleiben bestehen.

Im privaten Paket aus end20 ausführen. src, next und last entsprechen den Vorgängerblöcken. Ohne private Belege sind nur die synthetischen Tests möglich.

```sh
sha256sum -c SHA256SUMS
python3 -B -m unittest -q
python3 -B check20.py
python3 -B reconcile.py
python3 -B capital19.py
python3 -B report20.py > Bericht.html
```
