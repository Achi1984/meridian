# QF91–100 · Paperjournale und gemeinsames Risikobudget

Festlegung #3371. Keine Orders, keine Kontoänderung und keine Optimierung. Die Paperjournale dokumentieren simulierte Ausführungen. Keine Börsenbestätigung.

## Zuordnung und Zeit

- QF91 und QF92 lesen unveränderliche Git-Stände der beiden ALGO-Arme und der WLD-Baseline. Ereignisdateien, Gebühren, Funding, Slippage des WLD-Modells und Netto werden gegen die Konten geprüft. Bei ALGO ist keine zusätzliche Slippage im Journal gebucht. Fehlende Belege brechen die Auswertung ab.
- QF93 trennt Modellzeit und Meldezeit. Bei ALGO ist die Commit-Sekunde ein Näherungswert, ausgewiesen am Sekundenende. Eine Modellbeobachtung in derselben Sekunde gilt nicht als früher. Bei WLD zählt die Empfangszeit im Journal. Einstiegsverzug ab Modellstart, WLD-Ausstiegsverzug ab Ende der 30-Minuten-Kerze. Ein exakter Intrabar-Zeitpunkt fehlt.
- QF94 und QF95 vergleichen Arm, Ein- oder Ausstieg, Modellkerze und Positionsrichtung mit QF81. Das prüft Ereignisse, keine Ausführungspreise. Pro Minute zählt der zuerst gestartete Satz, auch bei Fehlern. Wiederholungen in späteren Minuten zählen einmal. Mehrdeutige Einträge im selben Satz führen zum Abbruch. Der erste Empfang bleibt erhalten. Nur Journal, nur Modell, verspätete Meldungen und frühere Beobachtungen bleiben getrennt. Das Abgleichfenster umfasst die letzten beiden vollständigen UTC-Tage nach Modellzeit. Ein späterer Abgleich ändert keinen früheren Bericht.

## Risiko

- QF96 reproduziert U und G mit je 1.000 USDT, EWMA 0,94 und nur vorher bekannten Ergebnissen. Den Basiswert für die Volatilität liefert das jeweilige ursprüngliche Nominal. Beide Seiten teilen innerhalb ihrer Variante maximal 10 / 0,055 USDT. G fasst gleichzeitige ALGO-Anfragen zusammen und lässt bei laufendem ALGO-Los kein weiteres zu. Die geschlossene Stichprobe ist eine historische Kontrollrechnung. Für die aktuelle Belegung zählt including_open.
- QF97 trennt drei Zeitachsen bei unveränderten Zuteilungen. Das Original gibt zum Modellende frei. receipt_visibility verwendet die gemeldeten Ein- und Ausgänge. delayed_release ist eine vorsichtige Belastungsprobe. Sie reserviert schon beim Modelleinstieg und gibt erst nach bekannter Schließung frei. Sie kann alte und neue Reservierungen gleichzeitig zählen. Kein gemessener Verlust und keine neue Handelsregel. Gleichzeitige Meldungen im Sichtbarkeitsvergleich werden gemeinsam verarbeitet.
- QF98 misst den Rückgang nur bei gemeldeten Abschlüssen separat von offenen Kursbewegungen. Die bedingte Nachrechnung verwendet nur Modellminuten mit passenden Positionen aller drei Arme, gleichem ALGO-Markpreis und passender Zeit. Abweichungen werden ausgelassen. Werte vor Kosten, keine Verlustsperre daraus abgeleitet. Unklare gleichzeitige Belegungen desselben Arms (z. B. ein WLD-Wechsel innerhalb der Ausstiegskerze) blockieren die Budgetrechnung.
- QF99 verwendet allein QF71 für die durchgehende Kontrolle ab 04.01.2027 00:00 UTC. Erster Bruch beendet die Folge. Die bestehende Sperre gilt bei mindestens 10 USDT offenem Verlust gemeinsam oder pro Asset bis zur Glattstellung. Nur vollständige Wochen mit 10.080 Minuten können ein Ergebnis liefern. Keine Ersetzung durch QF81.

## QF100 · Betrieb und Stichprobe

GitHub Actions erzeugt auf main bei Integration und täglich um 05:39 UTC ein JSON-Artefakt für 30 Tage. Der Bericht kombiniert den aktuellen Journalabruf mit getrennt abgegrenzten Beobachtungsfenstern. PR und manueller Aufruf testen nur die Journale. Keine Änderung der bestehenden Sammler. Bei Netzwerk- oder Datenfehlern gibt es keinen neuen Erfolgsbericht.

sample.json enthält die gekürzte technische Stichprobe vom 31.12.2026 mit Quellrevisionen. 39 Abschlüsse und ein offener WLD-Einstieg. In 36 lokalen Modellminuten von 11:49 bis 12:24 UTC gab es keine Positionswechsel. Getrennt davon ergab QF71-Lauf 52955096590 null gültige gemeinsame Minuten von 75. Die Historie zeigt nur einen zusätzlichen verhinderten ALGO-Einstieg und einen Unterschied von rund 0,17 USDT. Kein unabhängiger Nachweis für einen Vorteil.

Am 22.12.2026 um 11:00 UTC endete die WLD-Modellposition und die nächste begann. Der Ausstieg wurde um 11:13:58 und der Einstieg um 11:41:59 registriert. Die verzögerte Freigabe ergibt maximal 11,78 USDT Stressbelegung. Nach beiden gemeldeten Zeitpunkten und im ursprünglichen Modell waren es jeweils höchstens 10 USDT.

Lokal in research/qf91 mit Python 3.11+ und curl

```sh
python3 -B -m unittest
python3 -B audit.py > audit.json
```
