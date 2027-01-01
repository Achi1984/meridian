# WT31–60 · Regeln und Prüfungen

[Vorabplan #3731](https://github.com/Achi1984/meridian/issues/3731) und [Ergänzung](PLAN.md) vor Auswertung. Keine Nachjustierung der Schwellen. Alle vorab definierten Varianten, auch Gegenproben mit negativer Bilanz, sind in results.csv enthalten. Die WT30-Historie ist Entwicklungsmaterial. Mehrere Tests und überlappende Stichproben lassen keine unabhängige Bestätigung zu.

## Signale

- WT31–35. Binance USD-M über die WT30-Prüfungen, 15-Minuten-Kerzen, Funding und Open Interest. Bis zu 72 öffentliche Tardis-Tagesdateien für sechs Märkte. Es liegen nur die jeweiligen Monatsersten vor. Eine Meldung zählt nur bei gleichem Viertelstundenbalken für Ereignis und Empfang. Unbeobachtete Tage enthalten keine handelbaren Kaskadensignale. Der tatsächliche Anteil aller liquidierten Positionen ist unbekannt.
- WT36–40. burst prüft je Kerze mindestens drei verschiedene UTC-Ereignissekunden derselben Zwangsseite im halboffenen rollenden 60-Sekunden-Intervall. Qualifizieren beide Seiten, fällt der Balken aus. Nach Zwangskäufen geht plain short, nach Zwangsverkäufen long. follow handelt die Richtung der Zwangsorders. Kein weiterer Ausbruchsfilter bei burst.
- WT41–45. base nutzt WT30 mit 20 Kerzen, BTC über eine Stunde und 2,5-fachem Volumen. fade wartet auf den ersten Schluss zurück innerhalb der ursprünglichen Spanne einschließlich Grenzen in bis zu vier Folgekerzen. Nach Bruch des Hochs geht plain short, nach Bruch des Tiefs long. follow nutzt das identische Rückkehrsignal in der ursprünglichen Richtung. joint verlangt zusätzlich eine Kaskade in Ausbruchsrichtung im Ausbruchsbalken.
- WT46–50. regime ist nur ein gemeinsamer Filter für fade. BTC über 24 Stunden in Richtung des Gegentrades, OI über eine Stunde fallend mit 15 Minuten Verzögerung, letzter Funding-Satz vor dem Einstieg zulasten der Ausbruchsseite. Fehlende OI-Werte oder ein fehlender jüngerer Fundingtermin sperren die Auswahl.
- WT51–55. adaptive baut auf fade auf. Nach einem Schluss mit mindestens 1,5 % Gewinn geht die Hälfte zum folgenden Open heraus, der Stop des Restes auf Einstieg. Nach erneutem Schluss jenseits der ursprünglichen Ausbruchsgrenze wird am Folgeopen geschlossen. Bereits bestehende Stops und Ziele am Open haben Vorrang. Einstand ist vor Kosten.
- WT56–60. core enthält SOL, SUI und HYPE. transfer wendet exakt dieselben Regeln auf ALGO, WLD und DOT an. Dies ist ein Marktvergleich und keine Neuberechnung der spezialisierten Meridian-Strategien. Die Einzelmärkte starten mit eigenen 150 USDT. Halbjahre Dezember bis Mai und Juni bis November starten ebenfalls separat. Vorlauf dient nur der Signalbildung. Alle Angaben UTC.

## Abrechnung

Je Gruppe gleichzeitig höchstens eine Position. Einstieg zum ersten Open nach Bestätigung. Priorität nach Volumenverhältnis, Symbol und ältestem Ausbruch. Bei burst alphabetisch. 1 % Stopprisiko vor Kosten, 1,5 % Stop und 2,5 % Ziel. Bei beidseitiger Berührung im Balken zählt der Stop zuerst, bei Gaps über den Stop das Open. Offene Restpositionen am Periodenende zum Schluss bewertet. Für jeden geschlossenen Teil gilt Funding nach Einstieg bis einschließlich des Ausstiegsbalkenbeginns zum Open als Annäherung an den Markpreis. Unklare Abrechnungen sind ausgeschlossen, die belegte Zeit bleibt gesperrt.

- signals zählt Kandidaten vor Portfoliobelegung. trades zählt abgerechnete Positionen, missing die ausgesonderten. partial und invalid zählen Teilverkäufe und vorzeitige Ausstiege bei erneutem Ausbruch. end ist das Endkapital mit je 5 bp Gebühr und 2 bp Slippage auf Ein- und Ausstiegsumsätze. stress verdoppelt diese Kosten. dd_pct misst den größten Rückgang nur bei abgeschlossenen Trades.
- minus3 entfernt die drei besten UTC-Einstiegstage nach zusammengesetzter Rendite ohne Nachbesetzung. Dieser rückblickende Stresstest ist keine handelbare Regel. Bei weniger als vier Tagen ist er nicht aussagekräftig.
- Zeilen mit pair sind direkt vergleichbar. Beide Varianten erhalten dieselben Einstiege. Die nächste Position ist frühestens nach dem späteren Ausstieg möglich. Eine Fundinglücke sperrt beide Abrechnungen. Zeilen ohne pair erlauben sofortige Nachbelegung ab der nächsten Kerze und deshalb unterschiedliche Anzahlen.
- Keine Modellierung von Orderbuchtiefe, Latenz, Losgrößen oder Liquidationsschwellen. Die historischen Ergebnisse begründen keine Aktivierung.

## Reproduktion

Aus research/wt60 mit Python 3.11 oder neuer. Die benachbarten Ordner wt30, wt36 und scripts/basket96 sowie scripts/lab102 aus dem Repo werden benötigt. Der Archivabruf braucht Internetzugriff. Er schreibt results.csv und sources.json mit Quellprüfsummen. Der optionale Referenztest benötigt die separat geprüften Module cascade_ref und failure_ref auf dem Python-Suchpfad.

    python -m unittest discover
    python replay.py
    python reference_check.py
