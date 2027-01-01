# QT281–297 · Was bringt Kelly nach einem BTC-Ausbruch?

[Auftrag #3562](https://github.com/Achi1984/meridian/issues/3562) · [Datenvertrag BTC81–90](https://github.com/Achi1984/meridian/issues/3561)

## QT281–285 · Eingangskontrolle

Jeweils die drei relativ stärksten Altcoins in Ausbruchsrichtung, gleich gewichtet. Ein Termin gilt als Beobachtung, auch wenn drei Kontrakte beteiligt sind. Die Rechnung vergleicht drei getrennte Regeln.

| Regel | Zulässige Termine | Ausstieg |
|---|---|---|
| hold | alle auswertbaren | nach 72 Stunden |
| confirmed | nur bestätigte | nach 72 Stunden |
| trail | alle auswertbaren | individuelle Gewinnsicherung gemäß BTC81–90 |

Die Zeitpunkte, Richtungen und Bestätigungen in portfolios.csv müssen zum Protokoll events90.csv passen. Jedes auswertbare Ereignis braucht beide Kostenszenarien mit 11 und 22 Basispunkten je Seite. Doppelte Beobachtungen, ungültige Zahlen, Verluste über die isolierte Margin hinaus und Abstände unter vier Tagen führen zum Abbruch. Ausgeschlossene Termine bleiben im Protokoll erkennbar. Ein fehlender Termin in beiden Dateien lässt sich hier nicht entdecken.

## QT286–290 · Einsatz und Risiko

Alle sechs Vergleiche starten im Januar 2026 unabhängig mit 1.000 USDT. 2025 liefert nur Referenzdaten, 2024 bleibt außerhalb der Kelly-Rechnung. Long und Short teilen je Regel und Kostenannahme dieselbe Historie. Mindestens vier Tage Abstand erlauben den vollständigen Abschluss vor dem nächsten Signal, auch beim Halt über 72 Stunden nach 20 Minuten Wartezeit. Früher freigewordene Margin wird nicht neu belegt.

Die [Gewichtung aus QT261–280](../qt261-280/wallet.py) verwendet vor der Entscheidung mindestens 30 abgeschlossene zulässige Korbrenditen auf die Margin. Bei nichtpositivem Mittelwert bleibt das Konto in Cash. Sonst gilt ein Viertel des empirischen Kelly-Anteils mit Abschlag n/(n+30), begrenzt auf 1 % des Kontos. Auch übersprungene zulässige Termine zählen später zur Historie. Für confirmed bleiben durch den Filter abgelehnte Ereignisse außerhalb der Schätzung.

Höchstens 1 % gesamte isolierte Margin und bei 3× maximal 3 % gesamter Nominalwert je Vergleichskonto. Der jeweilige Betrag verteilt sich auf alle drei Kontrakte zusammen. Kosten und Funding stecken bereits in den Korbrenditen. Es gelten die Ausführungsannahmen aus BTC81–90, einschließlich möglicher Abweichungen von handelbaren Mindestmengen.

## QT291–297 · Auswertung

- summary.csv enthält den Endstand, den maximalen Rückgang zwischen abgeschlossenen Ereignissen und die Beiträge beider Richtungen. Unterjährige Verluste während einer Position können höher sein.
- fixed verwendet bei jedem zulässigen Ereignis 1 % Margin. matched nutzt die erst rückblickend bekannte mittlere Kelly-Quote über die zulässigen Ereignisse einschließlich Kelly-Pausen. Beide Kontrollen respektieren den jeweiligen Filter.
- tape.csv führt für jeden auswertbaren Termin die Entscheidung, die Zahl der vorherigen Referenzen, die Margin, den Nominalwert und das simulierte Geschäftsergebnis auf. Gründe sind filter, warmup, no_edge oder take.
- if_one_pct bewertet den Termin mit 1 % Margin auf Basis des Kelly-Kontostands unmittelbar vor dem Signal. Verpasste Gewinne und vermiedene Verluste werden für Filter und Kelly getrennt summiert. Diese lokalen Gegenrechnungen beinhalten keine eigenständige Wiederanlage.

Im Verzeichnis qt281-300 mit Python 3.11+ zuerst `python -m unittest test_wallet300` und dann `python wallet300.py ../btc81-90` ausführen. Erforderlich sind die beiden Eingangstabellen und das benachbarte Verzeichnis qt261-280. Der Lauf erzeugt summary.csv und tape.csv lokal und ersetzt gleichnamige Ausgaben. Keine Handelsverbindung.
