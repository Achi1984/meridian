# QF181–200 · Verzögerte Freigaben und blockierte Einstiege

Vorab #3921. Auswertung im vorhandenen lesenden QF131-Lauf mit --qf200. Die bestehenden drei Berichte bleiben erhalten. qf200.json teilt deren Journalstände. Kein neuer Zeitplan, keine Handelsregel und keine Änderung der Reservierungen.

## QF181–185 · Ursachen

QF101 hält das Risiko bis einschließlich Empfang der Ausstiegsmeldung. Je betroffener Anfrage zeigen blockers die damals gebundenen Positionen ohne gleichzeitige neue Anfragen. Bei pending_same_asset zählen beide ALGO-Arme als ein Markt. Bei budget_full und reduced sind alle früheren Bindungen sichtbar. last_hold_ms misst die Zeit bis zur letzten dieser Freigaben. Das ist bei einer Gesamtbudgetgrenze keine Schätzung des frühestmöglichen Wiedereinstiegs. Eine offene Bindung lässt die Restdauer unbekannt.

## QF186–190 · Kosten und Nutzen

Verglichen werden die eingefrorene G-Anfrage aus QF91 und ihre QF101-Reservierung. Beide Nominale werden separat auf ganze Kontrakte abgerundet. Nur für die fehlende Menge wird das ursprüngliche Journalnetto anteilig angesetzt, einschließlich der dort bereits erfassten Gebühren, Slippage und Fundingzahlungen. Positive Beträge sind verpasste Gewinne, negative vermiedene Verluste. guard_minus_model ist vermiedener Verlust abzüglich verpassten Gewinns. Nullanfragen bleiben separat. closed_only beschreibt nur abgeschlossene Fälle. complete_effect bleibt bei offenen betroffenen Positionen oder ohne betroffene Menge unbekannt.

Das ist eine Modellrechnung mit unveränderten Folgeanfragen. Sie isoliert die zusätzliche QF101-Sperre gegenüber G. Sie ermittelt weder den Wert sämtlicher ALGO-Gruppierungsregeln noch den Verlauf einer Strategie mit Wiederanlage.

## QF191–195 · Wochen und Meldungen

Alle verfügbaren Journalpositionen werden nach Einstieg getrennt. Ab 01.01.2027 UTC beginnt die Vorwärtsgruppe. Überträge zählen nur zur früheren Gruppe und sind zusätzlich in carry_into_forward sichtbar. Wochen beginnen Montag UTC und gelten erst nach Fortschritt aller drei Journale bis zum Wochenende als vollständig. Die angeschnittene erste Woche ist gesperrt. Offene Effekte bleiben unbekannt. Das ist eine Prüfung der Journalwochen. Für die strengere Prüfung jeder Marktminute gelten weiter die Lückensperren von QF180. Rollierende Berichte niemals summieren.

## QF196–200 · Gegenprobe

Für vollständig wegen derselben Anlage blockierte Einstiege wird bei bereits vor dem Eingang der Einstiegsmeldung gelöster ursprünglicher Bindung eine zusätzliche Preisprobe berechnet. Jeweils erstes QF111-Buch nach Eingang in derselben UTC-Minute, volle Menge auf der richtigen Buchseite, beide Gebühren, vor Funding. ALGO nutzt die obere Grenze der Git-Sekunde. Keine spätere Ersatzprobe bei unzureichender Tiefe. Wiederverwendete Bücher unter diesen Diagnosefällen werden gesperrt. Diese isolierte Probe prüft weder eine neue Budgetzuteilung zum Meldetermin noch tatsächliche Ausführungen. Die Elternjournale und das Archiv haben unterschiedliche Reichweiten.

exit_window übernimmt separat die quellgeprüften frühen Ausstiege von QF180. Es gibt keine Addition der beiden Szenarien. Lokale Prüfung im Modulverzeichnis mit python3 -B -m unittest.
