# Meridian · Regelprüfung zum AI Trading Guide

Stand 01.01.2027, Issue #3581. Offline, Python 3.12, nur Standardbibliothek.
Im Verzeichnis research/guide-desk mit `python -m unittest -v` ausführen.
Alle Beispieldaten sind künstlich. Keine Aussage zu erzielbarer Rendite.

| Seiten | Implementiert | Noch erforderlich |
| --- | --- | --- |
| 1–3 | Isolierte Simulation ohne Schlüssel oder Orderzugriff. Owner entscheidet über Aktivierungen. | Unabhängige fachliche Prüfung. Keine Kontoeinrichtung oder Auszahlungsversuche. |
| 4, 7–8 | signals.py prüft Zeit, Lücken, Referenzkurs, Trend 55/20 auf 4h und Umkehr auf 1h mit OI, Volumen und Nachrichtenstatus. | Historische Universen inklusive Delistings, Zeitstempel der Verfügbarkeit, Meldungen und Sperrfristen nachweisen. |
| 5–6 | audit.py registriert Versuche exklusiv je ID. Getrennte Daten, Kostenstress, Konzentration und Zufallsvergleich. | Laufprotokolle, unabhängige Neuberechnung, zeitliche Abstände, Parameterumfeld, Monatsausfälle und verzögerte Ausführung prüfen. |
| 9–11 | special.py bewertet Funding, beide Teilpositionen, Tokenfilter und Ausstieg anhand übergebener Kurse. | Verifizierte Orderbücher, Transaktionen, Wallet-Zuordnung und tatsächliche Verkaufskurse fehlen. |
| 12–13 | desk.py simuliert Reservierungen für Trend und Flush, Teilfüllungen, Doppelsignale und Stopps. | Keine dauerhafte Speicherung, Wiederanlaufprüfung oder Börsenanbindung. Carry und Tokens getrennt ohne Budgetfreigabe. |
| 14–15 | Interne Ereignisse und Prüfurteil REVIEW_ONLY. | Keine Zeitpläne, Berichte, externen KI-Dienste, Alarme, Demo- oder Live-Freischaltung. |

## Annahmen vor einem Datenlauf

Die Werte aus dem Guide dienen als Testparameter. Aktuelle Handelsgebühren sind separat nachzuweisen. Das Beispielkonto hat 5.000 USD. Das geplante Risiko inklusive Kosten beträgt höchstens 0,5 % pro Einstieg und 1,5 % insgesamt. Kurslücken können größere Verluste verursachen. Die Schwellen für Spread und Kostenanteil gelten strikt unter 0,05 % bzw. 10 %. Die doppelte Kostenprüfung bewertet dieselben Trades ohne erneutes Filtern. Der Tages- und Wochenverlust wird wie im Beispielcode an der aktuellen Equity gemessen. Eingaben gelten für einen einzigen Snapshot. Bei fehlendem Stopp muss der Aufrufer den Zeitablauf melden. close_required ist nur ein Prüfstatus.

Volumenrang, Nachrichten, Datenfrische, Kontostand und Schutzstatus kommen vom Aufrufer. Bei Trend bleibt der Nachlauf auch für Shorts bei 20 Kerzen. Für Flush zählt ein OI-Rückgang ab 5 %. Ein unabhängiger Schlusskurs ist immer erforderlich. Das nächste Open ist ein Modellpreis. Bei gleichzeitiger Ziel- und Stoppberührung zählt der Stopp zuerst.

## Beliebig viele Ideen gemäß #3583

Vor jedem Lauf mit register eine neue ID, Hypothese, Regeln, Kosten und Datenkennung im selben Versuchsverzeichnis festhalten. Auch Fehlschläge behalten. Für assess die Gesamtzahl der getesteten Varianten der Familie einschließlich abgebrochener Versuche übergeben. Vergleichsläufe müssen denselben Zeitraum, die Haltedauer und Kosten abbilden. Die einseitige empirische Überschreitungsrate mit Plus-eins-Korrektur wird mit der Versuchszahl multipliziert (Bonferroni). Bei vielen Versuchen können mehr als 1.000 Vergleichsläufe nötig sein. Mindestens 200 Trades über ein Jahr und mehrere Märkte werden konservativ allein auf unabhängigen Daten verlangt. Studien auf bereits ausgewerteten Daten bleiben explorativ.

Vor jeder weitergehenden Nutzung unabhängige Prüfung und Owner-Entscheidung einholen. Laufende Bots, bestehende Studien, iOS und Server bleiben unberührt.
