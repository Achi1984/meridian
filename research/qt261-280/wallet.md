# QT261–275 · Gemeinsame Margin für einen BTC-Ausbruch

[Auftrag #3555](https://github.com/Achi1984/meridian/issues/3555) · [Signale und Ausführung #3554](https://github.com/Achi1984/meridian/issues/3554)

## QT261–265 · Ereignisse und Kapital

Das Modell startet je Vergleich mit 1.000 USDT am 1. Januar 2026. Die Daten von 2025 dienen ausschließlich als Vorgeschichte. Die drei Körbe (verzögert, stark, alle), drei Hebel und zwei Kostenannahmen ergeben 18 getrennte Modellkonten. Ihre Gewinne lassen sich nicht addieren. Die Berechnung verwendet die von BTC71–80 bereitgestellten Renditen auf die Margin nach Kosten, Funding und modellierter Verlustgrenze.

Jeder Termin belegt höchstens 1 % des jeweiligen Kontostands als isolierte Margin für den gesamten Korb. Zu Beginn also höchstens 10 USDT, gleich verteilt auf drei oder sechs Kontrakte. Der Nominalwert ist die Margin mal Hebel. Das Modell unterstellt keine Nachschüsse und keine Verzinsung von Guthaben. Es lässt Bruchteile von Kontrakten zu. Die praktische Handelbarkeit kleiner Positionen bleibt offen.

Pro Datum sind alle sechs Symbole, je drei pro Gruppe, sowie dieselbe Richtung und Gruppierung über alle Hebel und Kosten erforderlich. Die Berechnung bricht bei unvollständigen Körben oder weniger als vier Kalendertagen zwischen Terminen ab. Vollständig fehlende Termine sind nur über das gesonderte BTC-Ereignisprotokoll erkennbar. Die 72 Stunden Haltedauer nach 20 Minuten Verzögerung enden damit vor dem nächsten Signal.

## QT266–270 · Kelly ohne Vorgriff

Pro Termin zählt die mittlere Marginrendite des Korbs einmal. Long und Short liefern eine gemeinsame Historie je Vergleich. Auch ausgelassene, vollständig beobachtete Ereignisse bleiben als Referenzen enthalten. Erst nach der jeweiligen Modellentscheidung wird die Rendite dieses Termins angefügt.

Bei weniger als 30 abgeschlossenen Ereignissen oder nichtpositivem arithmetischen Mittel bleibt die Zuteilung null. Ansonsten bestimmt das Programm per Bisektion die Quote f zwischen 0 und 1, welche die Summe von log(1 + f × Rendite) maximiert. Die Zuteilung ist das Minimum aus 1 % und f/4 × n/(n+30). Der Abschlag soll die unsichere Schätzung bei wenigen Terminen begrenzen. Auch nach 30 Terminen ist ein positiver Erwartungswert nicht belegt.

## QT271–275 · Kontrollrechnungen

- accounts.csv enthält Endstände in USDT sowie maximale Rückgänge in Prozent zwischen realisierten Kontoständen. Intratrade-Rückgänge können größer sein. Die Long- und Short-Beiträge in USDT erklären zusammen die Änderung des Kelly-Kontos.
- fixed verwendet immer 1 % Margin. matched wendet die rückblickend bekannte mittlere Kelly-Quote auf alle Termine an. Diese zweite Rechnung dient nur der Einordnung des Einsatzes.
- tape.csv dokumentiert jeden auswertbaren Korb, den Entscheidungsgrund, Referenzverluste an der Stressgrenze, zugeteilte Margin, Nominal, Gewinn und Kontostand. reference_hits zählt betroffene Einzelkontrakte auch bei ausgesetzten Terminen.
- if_one_pct bewertet denselben Termin mit 1 % ausgehend vom jeweiligen Kelly-Kontostand vor dem Termin. missed_usdt summiert die verpassten Gewinne und avoided_usdt den Betrag vermiedener Verluste nur für ausgelassene Termine. Beide Werte sind lokale Gegenrechnungen ohne eigene Wiederanlage.

Im Paketverzeichnis mit Python 3.11+ und der Standardbibliothek zuerst `python -m unittest test_wallet` und dann `python wallet.py PFAD_ZUR_LEGS_CSV` ausführen. Ohne Argument erwartet das Programm legs.csv im Arbeitsverzeichnis. Die Ausgabedateien accounts.csv und tape.csv werden dort neu geschrieben. Die Auswertung hat keine Börsenanbindung.
