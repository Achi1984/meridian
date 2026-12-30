# Wo die Paper-Strategien Geld verloren

**Beobachtung vom 30.12.2026.** Die [Inventur](../paper-inventory-2026-12-30/README.md) zählt zehn verschiedene Stoppkandidaten. Ein Urteil allein löst keinen Stopp aus. Die [27 Manifeste](SHA256SUMS) sind am [festen Archivstand](https://github.com/Achi1984/meridian/tree/f946defc32e27d6c74662a24ed2658658158ba9b/archive/paper-bots) einschließlich der dort gespeicherten Nutzdaten zurückgelesen und geprüft. In einem Checkout dieses Stands prüft `sha256sum -c /pfad/zu/SHA256SUMS` die Manifeste. Die Funktion `verify` in `scripts/paper_archive/archive.py` prüft zusätzlich Dateiliste, Größen und Inhalte. Das Feld `gaps` benennt fehlende Belege. Ein passender Hash belegt die Unversehrtheit des gespeicherten Inhalts.

Grid und Scalp waren bereits abgeschaltet. Die anderen 25 Verzeichnisse dokumentieren Zwischenstände. Bei Stable A/B bestätigt erst ein eigener [Stoppbeleg](https://github.com/Achi1984/meridian/tree/paper-archive/archive/paper-bots) mit separat geprüftem Abschlussmanifest die Stilllegung beider Varianten. Für die genannten gemeinsamen Jobs bleiben Datensammlung und noch offene Studien getrennt zu berücksichtigen. Keine Position wird zur Verschönerung des Endstands geschlossen.

## Lehren

- [BTC Grid, Scalp und Entry](BTC.md) · In der fallenden Phase verlor Grid vor allem mit dem Restbestand. Beim Scalp standen 55 Stopps nur sieben Zieltreffern gegenüber. Der Verlust blieb selbst ohne die abgerechneten Gebühren bestehen. Ohne fortlaufende Geld- und Briefkurse lässt sich der Anteil verspäteter Einstiege am Verlust nicht isolieren.
- [Top 100](RUNNER.md) · Die 98 Abschlüsse der Referenz verloren 37,87 USDT, bei modellierten Gebühren von 39,16 USDT. Early erreichte den Einstieg schneller und verlor nach modellierten Kosten 53,85 USDT. Nur acht beidseitig abgeschlossene Paare erlauben den direkten Vergleich. Gegenwind bei der Marktbreite ging mit größeren Verlusten einher. Fehlende Beobachtungen bleiben unbekannt.
- Stable A und B realisierten am Stichtag −52,70 und −60,00 USDT bei je 80 Abschlüssen. Einschließlich fünf offener Positionen je Konto ergaben sich −30,85 und −38,16 USDT. Der Ausschluss von USD-Stablecoins beseitigte den Verlust in dieser Stichprobe nicht. Beide Varianten teilen Signale.
- Bei Maker108 verhindern Lücken in der historischen Ausführungsdokumentation eine belastbare Trennung von Kosten und Ausführung. Das Schattenkonto V12.136 hat keine unabhängige vollständige Transaktionsreihe. Eine andere Börse oder ein anderer Einstieg genügt auch bei V12.176 nicht für die Zuschreibung eines negativen Jahres an das aktuelle Konto.

## Ein Vorschlag für eine spätere Prüfung

**Eintritt nur bei ausreichend geringem sofortigem Rückverkaufsverlust im Runner.** Ein Ausbruch kann schon durch Gebühren und geringe Tiefe zu viel kosten. Vor der Buchung einmal für denselben Betrag im ersten zeitgleich verfügbaren OKX-Buch Kauf und sofortigen Verkauf über alle benötigten Preisstufen durchrechnen. Nur einsteigen, wenn der Verlust höchstens 0,60 % des Kaufbudgets beträgt. Die Grenze ist ein Vorschlag. Es gab keine Suche nach dem besten Wert.

- Als Quelle dienen die öffentlichen, zeitgestempelten Discovery-Ereignisse und die vorhandenen OKX-Geld- und Briefseiten. Keine späteren Buchstände am Einstieg einsetzen. Fehlende oder unvollständige Tiefe führt zu einem protokollierten Auslassen.
- Je 1.000 USDT, fünf Plätze, je 100 USDT. Referenz und Kandidat verwenden dieselben Stopps, Ausführungszeitpunkte, Rundungen, Restmengen und sonstigen Ausstiege. Je Seite 20 Basispunkte Gebühr plus beobachteter Spread und Tiefeneffekt. Spot ohne Funding. Belastungsprobe mit doppelten Gebühren und doppeltem modellierten Preisnachteil bei unveränderter Signalauswahl.
- Vorab Datenquelle, UTC-Start und Ende, Regeln, Kosten und unveränderlichen Code festhalten. Erst das nächste bis dahin ungesehene 90-Tage-Fenster verwenden. Mindestens 30 Abschlüsse je Arm, positives Netto auch ohne die drei besten Trades und unter Kostenstress, höheres Netto und kein größerer maximaler Rückgang als die Referenz. Bei unvollständigen Bewertungen bleibt das Ergebnis offen. Fehlschläge und Auslassungen mitzählen.

Kein Strategietest oder Neustart durch diesen Vorschlag. Maximal eine neue Idee je Woche. Ein neuer Bot setzt einen bestandenen Backtest und Christophs Freigabe voraus.
