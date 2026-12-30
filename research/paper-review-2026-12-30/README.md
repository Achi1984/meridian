# Wo die Paper-Strategien Geld verloren

**Beobachtung vom 30.12.2026.** Die [Inventur](../paper-inventory-2026-12-30/README.md) zählt zehn verschiedene Stoppkandidaten. Ein Urteil allein löst keinen Stopp aus. Die [28 Manifeste](SHA256SUMS) sind am [festen Archivstand](https://github.com/Achi1984/meridian/tree/5b35c9d9ac686d8129ad9b7b8a9a1bd288517039/archive/paper-bots) einschließlich der dort gespeicherten Nutzdaten zurückgelesen und geprüft. In einem Checkout dieses Stands prüft `sha256sum -c /pfad/zu/SHA256SUMS` die Manifeste. Die Funktion `verify` in `scripts/paper_archive/archive.py` prüft zusätzlich Dateiliste, Größen und Inhalte. Das Feld `gaps` benennt fehlende Belege. Ein passender Hash belegt die Unversehrtheit des gespeicherten Inhalts.

**Am 30.12. um 23:20 UTC (31.12. um 00:20 Uhr in Wien) wurden ausschließlich die beiden Stable-Varianten gestoppt.** Das [Abschlussarchiv](https://github.com/Achi1984/meridian/tree/03b9bf191b0855c7fe608140a2f8b551008a314e/archive/paper-bots/top100-runner-stable-ab/snapshots/e28a6e240bb68de271497bd06b4b200d0215b671) wurde vor dem [Stoppbeleg](https://github.com/Achi1984/meridian/blob/5b35c9d9ac686d8129ad9b7b8a9a1bd288517039/archive/paper-bots/top100-runner-stable-ab/stopped.json) aus Git zurückgelesen. Im [Lauf](https://github.com/Achi1984/meridian/actions/runs/52860870095/job/163641929144) lief der Stopp getrennt von der Nachsicherung früherer BTC-Artefakte.

| Konto | Abschlüsse | Gewinnfaktor | Realisiert | Bei Stopp offen | Endwert inkl. Positionen |
|---|---:|---:|---:|---:|---:|
| Stable A | 80 | 0,673 | −52,70 | 5 | 967,67 USDT |
| Stable B | 80 | 0,634 | −60,00 | 5 | 960,36 USDT |

Jede Variante startete mit 1.000 USDT. Das letzte verfügbare Kaufgebot abzüglich Modellgebühr bewertet die Restmengen. Der Endwert weicht wegen neuer Kurse vom früheren Inventurstand ab. Die zehn Positionen sind im Archiv als „bei Stopp offen“ ausgewiesen. Es wurde kein Verkauf gebucht.

Grid und Scalp waren bereits abgeschaltet. Ihre Kernarchive sind zwei der 27 ursprünglichen Manifeste. Die 25 anderen sind Zwischenstände. Die 28. Prüfsumme betrifft den Abschluss von Stable A/B. Zusätzliche [BTC-Lieferungen](https://github.com/Achi1984/meridian/tree/paper-archive/archive/paper-bots) enthalten eigene Manifeste. Die Prüfsummenliste ist kein Vollständigkeitsnachweis für diese laufende Nachsicherung.

## Lehren

- [BTC Grid, Scalp und Entry](BTC.md) · In der fallenden Phase verlor Grid vor allem mit dem Restbestand. Beim Scalp standen 55 Stopps nur sieben Zieltreffern gegenüber. Der Verlust blieb selbst ohne die abgerechneten Gebühren bestehen. Ohne fortlaufende Geld- und Briefkurse lässt sich der Anteil verspäteter Einstiege am Verlust nicht isolieren.
- [Top 100](RUNNER.md) · Die 98 Abschlüsse der Referenz verloren 37,87 USDT, bei modellierten Gebühren von 39,16 USDT. Early erreichte den Einstieg schneller und verlor nach modellierten Kosten 53,85 USDT. Nur acht beidseitig abgeschlossene Paare erlauben den direkten Vergleich. Gegenwind bei der Marktbreite ging mit größeren Verlusten einher. Fehlende Beobachtungen bleiben unbekannt.
- Stable A und B realisierten am Stichtag −52,70 und −60,00 USDT bei je 80 Abschlüssen. Einschließlich fünf offener Positionen je Konto ergaben sich −30,85 und −38,16 USDT. Der Ausschluss von USD-Stablecoins beseitigte den Verlust in dieser Stichprobe nicht. Beide Varianten teilen Signale.
- Bei Maker108 verhindern Lücken in der historischen Ausführungsdokumentation eine belastbare Trennung von Kosten und Ausführung. Bei V12.136 betreffen die 39 Abschlüsse nur das Kontrollkonto. Die alternative Preisregel hat keinen bewerteten Abschluss. Eine andere Börse oder ein anderer Einstieg genügt auch bei V12.176 nicht für die Zuschreibung eines negativen Jahres an das aktuelle Konto.

## Vor einer weiteren Stilllegung

| Stoppurteil | Was noch zu trennen oder zu sichern ist |
|---|---|
| Runner und Early | Early liefert die zweite Hälfte des Paarvergleichs. Dessen Abschluss auf denselben Zeitpunkt legen. Die Kennzeichnung belegter Plätze und die Rangstudie brauchen die Referenzentscheidungen des Runner. |
| Breadth original und noUsdPegs | Scan-Abdeckung vom ursprünglichen Konto entkoppeln. Den Paarvergleich mit der noch offenen dritten Variante auf einen gemeinsamen Endzeitpunkt begrenzen. |
| Maker108 | Die Tiefenmessung und Ablehnungen speisen weitere Konten. Keine allgemeine STOP-Datei setzen. Vor dem Abschalten die kurzlebigen Actions-Belege und alle offenen Limits sichern. |
| V12.136 | Nur die Kontrolle ist negativ. Die Einzelaufteilung ist im [Nachtrag](https://github.com/Achi1984/meridian/tree/paper-archive/archive/paper-bots/v12-winners140/supplements/control-51269900065) belegt. Die getrennte Datenerfassung und übrigen Winners-Konten müssen erhalten bleiben. |
| BTC Original und Quartil | Das Verlusturteil stammt aus 2025. Den Vergleich gegen Directional separat abschließen und weiterhin stündlich Kerzen und Funding für die andere Variante und die Dashboard-Prüfung liefern. |

Diese acht Zwischenstände lösen keinen automatischen Stopp aus. Pro Konto sind ein aktueller, zurückgelesener Abschlussstand und eine separate Sperre gegen weitere Buchungen nötig.

**Nachtrag zur Inventur.** Für V12.136 belegt das [Originalartefakt](https://github.com/Achi1984/meridian/actions/runs/51269900065/artifacts/17635382827) die beiden zusammen gebuchten Ausstiege von ONDO (−35,30) und PUMP (−56,10 USDT). Mit den 37 übrigen Einzelabschlüssen ergibt sich ein Profitfaktor von 0,569 und ein realisiertes Netto von −219,84 USDT. Ohne die drei größten Gewinner verbleiben −336,55 USDT. Die fixierte Inventur vor diesem Nachtrag enthält hier noch keinen Profitfaktor.

## Ein Vorschlag für eine spätere Prüfung

**Eintritt nur bei ausreichend geringem sofortigem Rückverkaufsverlust im Runner.** Ein Ausbruch kann schon durch Gebühren und geringe Tiefe zu viel kosten. Vor der Buchung einmal für denselben Betrag im ersten zeitgleich verfügbaren OKX-Buch Kauf und sofortigen Verkauf über alle benötigten Preisstufen durchrechnen. Nur einsteigen, wenn der Verlust höchstens 0,60 % des Kaufbudgets beträgt. Die Grenze ist ein Vorschlag. Es gab keine Suche nach dem besten Wert.

- Als Quelle dienen die öffentlichen, zeitgestempelten Discovery-Ereignisse und die vorhandenen OKX-Geld- und Briefseiten. Keine späteren Buchstände am Einstieg einsetzen. Fehlende oder unvollständige Tiefe führt zu einem protokollierten Auslassen.
- Je 1.000 USDT, fünf Plätze, je 100 USDT. Referenz und Kandidat verwenden dieselben Stopps, Ausführungszeitpunkte, Rundungen, Restmengen und sonstigen Ausstiege. Je Seite 20 Basispunkte Gebühr plus beobachteter Spread und Tiefeneffekt. Spot ohne Funding. Belastungsprobe mit doppelten Gebühren und doppeltem modellierten Preisnachteil bei unveränderter Signalauswahl.
- Vorab Datenquelle, UTC-Start und Ende, Regeln, Kosten und unveränderlichen Code festhalten. Erst das nächste bis dahin ungesehene 90-Tage-Fenster verwenden. Mindestens 30 Abschlüsse je Arm, positives Netto auch ohne die drei besten Trades und unter Kostenstress, höheres Netto und kein größerer maximaler Rückgang als die Referenz. Bei unvollständigen Bewertungen bleibt das Ergebnis offen. Fehlschläge und Auslassungen mitzählen.

Kein Strategietest oder Neustart durch diesen Vorschlag. Maximal eine neue Idee je Woche. Ein neuer Bot setzt einen bestandenen Backtest und Christophs Freigabe voraus.
