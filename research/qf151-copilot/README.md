# QF158–160 · Synthetische Wochenreferenz

Unabhängige Offline-Gegenprüfung für #3416 und #3418, keine Auswertung von
Marktdaten und kein Nachweis für Handel oder Ausführung. Die Referenz erwartet
je Arm Mengen beobachteter UTC-Minuten sowie bereits ausgewählte erste
Warnungen mit ihrem strikten Journalpaar-Status. Sie trifft keine Auswahl von
Warnungen und ersetzt keine fehlenden Preise oder Kosten.

Das halboffene Fenster wird an UTC-Montagen und am Phasenwechsel
01.01.2027 00:00 UTC geteilt. Nur eine vollständige Kalenderwoche von Montag
bis Montag ohne fehlende Minuten, ohne fehlgeschlagene strikte Paare und mit
mindestens einem strikten Paar ist freigegeben. Teilwochen, leere Wochen und
fehlende Evidenz bleiben mit Sperrgründen sichtbar. Die Referenz ist kein
Anschluss an einen QF151-Bericht; ein Abgleich mit dessen Ergebnissen steht aus.

Lokal und offline:

    cd research/qf151-copilot
    python3 -B -m unittest -v
