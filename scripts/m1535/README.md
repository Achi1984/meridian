# M15.31–35 · Listing-Reihenfolge und Squeeze-Warnungen

**Entscheidung vom 24.12.2026** · Keine neue Handelsregel. Die Ergebnisse beruhen auf den bekannten 112 Kontrakten aus M15.30 bis November 2026. Nur historische Konten, keine Änderung an laufenden Systemen. 2027 ist reserviert.

[Vorabplan #2483](https://github.com/Achi1984/meridian/issues/2483) · [Claude #2484](https://github.com/Achi1984/meridian/issues/2484) · [Auswertung](summary.csv) · [Konten](runs.csv) · [Trades](trades.csv)

## M15.31 · Woher kommt der Unterschied?

Der Einstieg ist immer am 30. Tag nach dem ersten archivierten Binance-Handelstag. Die OKX-Kontrakte sind damit beim Einstieg unterschiedlich alt. Claude ordnet alle 112 Starttage aus M15.10 zu. Gleicher UTC-Tag bedeutet keine sekundengleiche Erstnotierung. Die beiden Untergruppen sind Beiträge zum Konto mit abweichenden Tagen. Sie werden hier ohne Neubelegung getrennt ausgewiesen.

| Erster Handelstag | Stopps ohne Warnung | Kurs | Funding | Kosten | Netto | Änderung bei Vollausstieg |
|---|---:|---:|---:|---:|---:|---:|
| Gleich |17/47|461,84|−21,07|16,13|424,64|−11,75|
| Binance früher |23/38|4,01|−17,68|13,30|−26,96|+183,22|
| OKX früher |15/27|112,14|+5,56|9,37|108,34|+49,34|

[Aufteilung nach Jahr](timing.csv) und [je Kontrakt](attribution.csv). Die höchste Stoppquote und der kleinste Kursbeitrag liegen bei früherem Binance-Start. Von 183,22 USDT Verbesserung entfallen 166,23 auf 2025. Ohne die beste Woche für die Differenz bleiben 123,54. Bei früherem OKX-Start bleiben 15,81. Alle drei Gruppen sind 2023 bis 2026 vertreten, mit unterschiedlichen Fallzahlen. Ein Einfluss des Listingzeitpunkts lässt sich von Coin-Auswahl und Marktphase nicht kausal trennen.

## M15.32 · Tatsächlich gemeldete Zwangskäufe

[Abdeckung](coverage.csv) · [Warnungsfenster](validation.csv) · [Archivlauf](https://github.com/Achi1984/meridian/actions/runs/51668619449). Alle 23 benötigten direkten Binance-Tagesdateien lieferten HTTP 404. Beim [CryptoHFTData-Archiv](https://www.cryptohftdata.com/docs/rest-liquidations) fallen sechs der 21 Warnungen in den Archivzeitraum ab 28.06.2025. 28 von 36 Stunden waren lesbar. Die 15 älteren Warnungen bleiben ungeklärt. Fehlende Stunden sind keine Nullmeldungen.

Vor XAN, TRUST, 0G, JCT, ZKP und MOONSHOT liegen insgesamt 56 gemeldete BUY-Ereignisse im dreistündigen Vorfenster. Jeweils mindestens eine Meldung mit Empfang vor der Warnung. Vier vollständige Vorfenster, bei ZKP zwei Stunden, bei MOONSHOT eine. Im Nachfenster 28 Meldungen in 13 verfügbaren Stunden, nur zur Diagnose. Gezählt werden beobachtete Meldungen mit Ereignis- und Archivstunde im jeweiligen Fenster. Binance veröffentlicht Stichproben. Zwangskäufe belegen einzelne Short-Liquidationen, aber ohne vergleichbare Zeitfenster ohne Warnung weder eine außergewöhnliche Häufung noch eine Prognoseleistung.

## M15.33 · Halbe Position schließen

Bei der ersten Warnung aus M15.27 schließt die Simulation am folgenden Stundenopen die Hälfte. Die andere Hälfte behält ihren Stopp und die ursprüngliche Laufzeit. Beide Teile werden bis zum jeweiligen Ausstieg bewertet. Der Platz bleibt bis zum letzten Ausstieg belegt.

| Gruppe | Halbausstieg netto | Max. Rückgang | Doppelte Kosten | Ohne beste 5 | Kombinierter Stress |
|---|---:|---:|---:|---:|---:|
| Gleicher Tag |418,76|3,03 %|408,56|−36,81|−117,56|
| Andere Tage |197,65|4,59 %|186,28|−321,54|−332,92|

Die Halbierung liegt in diesen Konten rechnerisch genau zwischen Halten und Vollausstieg. Das gepaarte 95%-Intervall der wöchentlichen Nettodifferenz zu Halten liegt bei −0,226 bis +0,181 bzw. +0,089 bis +0,933 USDT. Das zweite Konto profitiert im historischen Mittel, bleibt unter Stress negativ.

## M15.34 · Long nach Warnung

Ohne Bestätigung ergeben sich aus acht und dreizehn hypothetischen Long-Trades −28,32 und −16,07 USDT. Mit belegtem Zwangskauf vor der Warnung verbleiben zwei und vier Trades mit −19,87 und −29,23 USDT. Nur ZKP schließt positiv. Die sechs Fälle sind eine zeitlich selektierte Teilmenge des ersten Vergleichs. Der Test liefert keinen Grund für eine automatische Umkehr.

## M15.35 · Gemeinsame Prüfung

Wie [M15.30](../m1530/README.md) mit 5.000 USDT, vier Plätzen zu je 250 USDT, 10 % Nettostopp, Funding und 7 Basispunkten je Seite. Stress schließt Einstiege 2025 aus, verwendet 14 Basispunkte je Seite und zusätzlich 50 Basispunkte gegen die Position am Stopp und zieht die fünf besten positiven UTC-Einstiegswochen ohne Nachbelegung ab. Die Auswahl der Warnungen für Long basiert in allen Szenarien auf der fixierten Liste aus M15.30. Long ist ein eigenständiges Konto ohne gleichzeitige Verrechnung mit Short, bewertet zu OKX-Stundenopens ohne historischen Ask-VWAP. Ausführung eine Stunde nach Warnung, maximal zwölf Stunden. Kosten und Funding ab dem eigenen Einstieg. Maximaler Rückgang auf Stundenbasis.

5.000 gepaarte zirkuläre Vierwochenblöcke einschließlich Leerwochen, Seed 1520, explorative 95%-Intervalle. Vergleich gegen unveränderte Shorts bzw. bei Long gegen Cash. Sämtliche 24 Referenz- und Warnungsszenarien wurden auf Netto, maximalen Rückgang und Rest nach Abzug der besten Wochen abgeglichen. Null Trades bedeuten fehlende Evidenz. Es gibt keine unabhängige Bestätigung.

## Reproduktion

Die Eingaben und Nachbarstudien von M15.30 beibehalten. Im separaten Archivverzeichnis mit jobs.csv und fetch35.py unter Python 3.11 mit pyarrow 19.0.1 und zstandard 0.23.0 einmal python fetch35.py 0 ausführen. Die öffentlichen Archive können Lücken enthalten und sich nachträglich ändern. Die gespeicherten Prüfsummen beziehen sich auf den verwendeten Stand. Aus scripts/m1535 mit NumPy und pandas ausführen.

    python run35.py .. ../raw1510 ../raw1530 ../raw1535
    python -m unittest discover
