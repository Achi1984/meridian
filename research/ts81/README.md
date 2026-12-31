# TS81 und TS91–93 · Öffentliche Stichproben

Seit #3339 bleiben Viertelstunden und Fünf-Minuten-Frist unverändert. Vier unterscheidbare UTC-Auslöser (14, 29, 44, 59) starten eine Minute vor dem Ziel statt eine Minute danach. Der Prozess wartet bis zur Viertelstunde. Keine Vorwegnahme von Preisen. Das Skript ordnet die jüngste Auslösung derselben Cron-Zeile zu. Eine Ausführungsverzögerung um eine volle Stunde ist anhand der Zeile allein nicht erkennbar. GitHub garantiert keinen pünktlichen Start.

Je Slot um :00, :15, :30 und :45 wird die tatsächliche Empfangszeit pro Markt geprüft. Maximal 300.000 ms ab Slotbeginn einschließlich. Die TS71-Grenzen von 1 s Buchalter und 5 s Abfragezeit bleiben erhalten. Nur die erste Ausführung eines geplanten Jobs ist zulässig. Keine Wiederholung verspäteter Proben. Mehrfach belegte Intervalle werden bei der Zusammenführung verworfen. Lokale Läufe, PRs und Pushs sind Kontrollproben. Ein erfolgreicher Download kann verspätet sein. Die Felder quality und slot in sample.json sind für Schema 2 maßgeblich.

TS91-Basis vor der Umstellung in baseline91.json. Fünf abgeschlossene Slots ab 31.12.2026 08:45 UTC bis ausschließlich 10:00 UTC. In drei von fünf Fällen kamen beide Märkte rechtzeitig an. Die Einstufung für Schema 1 basiert mangels explizitem Ziel auf der Viertelstunde des Prozessstarts. Der neue Zeitplan muss sich separat bewähren.

Ausschließlich öffentliche Abrufe. 20 Preisstufen für ALGO und WLD, unabhängige Paper-Zusammenfassungen, kein Handel. Die Papierdaten können älter sein als die Quote. Weder Signale noch Fills sind nachgewiesen. Beobachtungsgrößen 1.000 USDT ALGO und 100 USDT WLD. initial.json enthält die erste manuelle Probe. Teilresultate werden bei Fehlern gespeichert. Artefakte ts81-RUN-ATTEMPT verfallen nach 30 Tagen. Anhalten über den eigenen TS81-Workflow.

Lokal python3 -m unittest und python3 measure.py. Für timing.grid die entpackten Stichproben als Liste sowie UTC-Viertelstundengrenzen in Millisekunden übergeben, Ende exklusiv. Historische TS81-Funktion observe.coverage bleibt nur für Schema 1 erhalten. Keine Umdeutung fehlender Slots in Nullrenditen.
