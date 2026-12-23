# Acht Trading-Prompts im Meridian-Check

**Den größten Zusatznutzen haben die unabhängige Gegenprüfung auf Blatt 05 und der Abgleich zwischen Simulation und Paper-Ausführung auf Blatt 08.** Ein Beispiel liefert [M13.16–20](../regime/README.md). Der Kaufanteil einer einzelnen Minute führte bei 219 von 549 Kursverläufen zu anderen Alarmsignalen als der Anteil über 15 Minuten. Der Abgleich einzelner Zeitpunkte deckte die Abweichung auf.

| Blatt | Entscheidung für Meridian |
|---|---|
| 01 Architektur | Forschung, Risikoprüfung und Ausführung getrennt halten. Für [#2355](https://github.com/Achi1984/meridian/issues/2355) genügen die isolierten Forschungsdateien. |
| 02 Leitung | GitHub-Issue und Entwurfs-PR für Zuständigkeit, Datenstand, Prüfergebnis und offene Entscheidung nutzen. Eine zweite Aufgabenliste würde Pflegeaufwand erzeugen. |
| 03 Scanner | Für jede Beobachtung Quelle, Messzeit und früheste Nutzbarkeit ausweisen. Fehlendes Open Interest als Datenlücke zählen. Keine neue nächtliche Suche einrichten. |
| 04 Strategielabor | Pro Idee eine eindeutige Regel mit Zeitpunkt, Einheit und Ausführungsverzug festlegen. Jede Variante einschließlich verworfener Ansätze protokollieren. |
| 05 Backtest | Dieselben Ein- und Ausstiege unabhängig nachrechnen. Die pauschalen Vorgaben für 70/30-Aufteilung, 100 Trades, t-Wert und Deflated Sharpe ersetzen die Vorabregeln nicht. Bereits betrachtete Historie bleibt explorativ. 2027 bleibt gesperrt. |
| 06 Risikolimits | Den Wiedereinstieg wie eine neue Risikoerhöhung prüfen. Testfälle mit Verlusten, Gebühren und offenen Positionen verlangen. Keine Grenzwerte aus der Vorlage übernehmen. Schreibschutz im Prompt allein garantiert keine technische Sperre. |
| 07 Ausführung | Für die Analyse sind Ausführungsprotokolle mit Signal-ID und Zeitstempeln nützlich. Keinen weiteren Bot starten, keine Order wiederholen, keine laufenden Tests umstellen. |
| 08 Nachtbericht | Einen kurzen Bericht aus vorhandenen Daten erstellen. Zuerst klären, ob Regelversion, Markt, Zeitraum und Signale vergleichbar sind. Keine automatische Optimierung und kein neuer Zeitplan. |

## Prompt für die unabhängige Gegenprüfung

> Prüfe Meridian M13.21–25 ausschließlich lesend anhand von #2355, dem angegebenen Commit und den zugehörigen Eingaben und Journalen bis einschließlich 30.11.2026 UTC. Öffne keine Daten von 2027. Ändere keine Dateien, Konten, Zeitpläne oder Bots. Berechne die folgenden Werte im Speicher nach und nenne für jeden Befund Datei und Zeile oder Signal-ID.
>
> 1. Prüfe, ob Tag 55 und 65 dieselbe Regel wie Tag 60 verwenden und ob fehlende spätere Daten einen früheren Einstieg beeinflussen. Berichte für jedes Alter zulässige Fälle, Datenlücken und tatsächlich ausgeführte Trades.
> 2. Prüfe für den ersten Squeeze den Entscheidungszeitpunkt, den mindestens fünf Minuten alten OI-Wert und den exakt 15 Minuten davor liegenden Wert. Kennzeichne fehlende Werte. Gleiche die Ausführungszeitpunkte unabhängig ab.
> 3. Rechne eine Reduktion mit und eine ohne Wiederaufbau nach. Prüfe Stoppvorrang, Gebühren je Teilstrecke, Funding-Vorzeichen, Margin und Risikobudget. Kontrolliere beim gemeinsamen Konto die gleichzeitig offenen Long- und Short-Positionen.
> 4. Vergleiche je Zeitblock Netto, Drawdown und doppelte Kosten ohne die fünf besten positiven Einstiegswochen mit dem Journal. Führe für jede Vorabregel den Status erfüllt, verfehlt oder ungeprüft an. Melde die erste Abweichung mit Soll- und Istwert. Bei fehlenden Nachweisen bleibt die Prüfung offen. Keine Parameteränderung oder Handelsfreigabe.

## Prompt für einen Morgenbericht auf Abruf

> Fasse die vorhandenen, freigegebenen Meridian-Berichte und Paper-Journale in höchstens 150 Wörtern zusammen. Arbeite nur lesend. 2027 bleibt gesperrt. Keine Kontozugriffe, Änderungen oder Zeitpläne. Beginne mit Datenstand, Zeitzone, Strategieversion und Zahl vergleichbarer Signale. Trenne historische Simulation und Paperbetrieb.
>
> Vergleiche nur gleiche Märkte, Versionen, Zeiträume und Signal-IDs. Zeige ausgeführte, fehlende und blockierte Signale getrennt. Nenne die größte belegte Abweichung bei Kosten, Ausführungszeit oder Positionsgröße mit Quelle. Unterscheide technische Ausfälle, Datenlücken und mögliche Strategieabweichungen. Fehlen passende Daten, schreibe „Vergleich offen“ und nenne die fehlende Quelle. Schließe mit höchstens drei belegten Prüfschritten und höchstens einer nötigen Entscheidung. Wenn kein Eingriff begründet ist, sage das ausdrücklich.
