# TTF181–210 | Historische Top 100 und Trendphasen

[Vorabplan #3879](https://github.com/Achi1984/meridian/issues/3879) auf #3877. Alle Jahre 2022–2026 wurden bereits für Entwicklung genutzt. Die dynamische Regel fällt durch. Keine Freigabe und keine nachträgliche Auswahl günstigerer Schwellen.

## TTF181–190 · Qualität der Aufwärtsphasen

TTF135 erkennt 17 zusammenhängende Aufwärtsphasen. Die Dauer zählt ausschließlich seit dem letzten Wechsel. Wochenrenditen laufen vom Modell-Open vor Umschichtung bis zum nächsten Modell-Open vor Umschichtung einschließlich dazwischen anfallender Kosten.

| Wochen | Anzahl | TTF135 Mittel | Top 100 Mittel | TTF135 positiv | Top 100 positiv |
|---|---:|---:|---:|---:|---:|
| Erste vier | 48 | +2,51 % | +0,14 % | 28 | 21 |
| Ab Woche fünf | 36 | +0,38 % | −1,17 % | 15 | 11 |
| Start mit Fortsetzung | 12 | +2,53 % | +1,42 % | 7 | 7 |
| Start ohne Fortsetzung | 5 | −2,57 % | −5,15 % | 2 | 1 |

Die letzten zwei Zeilen sind Teilmengen der ersten Zeile. Nur die spätere Diagnose nutzt die Folgewoche. Ein Fehlstart bedeutet hier das sofortige Ende des breiten Aufwärtssignals. Bei den fünf Fehlstarts lagen durchschnittlich 59,2 von 99 weiteren Coins im Siebentagesplus, bei den zwölf fortgesetzten Starts 47,75. Die kleine Stichprobe stützt keine einfache Mindestbreite. Wochen eines Trends sind abhängig.

## TTF191–195 · Auswahl

Die Zeitpunkte und Schutzregeln bleiben TTF135 einschließlich der ursprünglichen Fünf-Coin-Breite. Nur in den 84 breiten Aufwärtswochen wird der Altanteil neu bestimmt. Verwendet werden 269 historische Sonntagsarchive von CoinMarketCap. Das jüngere Archiv liegt acht Tage vor dem Montag, das ältere weitere 56 Tage zurück. Auswahl unter den damals auf beiden Listen vertretenen Rängen 2–100 nach Preisverhältnis in USD über acht Wochen. Identische ID, eindeutiges unverändertes Symbol aus A–Z und Ziffern, Ausschluss über verfügbare Stablecoin- und Wrapped-Tags. Bei Gleichstand zählt der bessere aktuelle Rang. Der Kandidat muss BTC schlagen. Die Kontrollgruppe nutzt dieselben Regeln beschränkt auf ETH, SOL, XRP, ADA, BNB.

50 % des ungekürzten Wochenziels gehen an den Spitzenreiter, wenn sein Binance-USDT-Spot-Schluss am Archivtag höchstens 10 % vom CMC-Preis abweicht. Sonst bleibt der Anteil in BTC. Kein Nachrücken. In 70 Wochen gelang der Preisabgleich für 29 unterschiedliche IDs. 14 Mal fehlte der Preis. RNDR und RENDER sind zwei Symbole derselben CMC-ID. Kursabgleich und Ticker sind kein vollständiger Identitäts- oder Liquiditätsnachweis. Fehlende Archive können die Auswahl beeinflussen. Eine Notierung beim Ausstieg wird nicht als Auswahlkriterium genutzt. Fehlende benötigte Ausführungspreise brechen den Lauf ab.

## TTF196–205 · Konzentration und Teilschutz

Im Hauptlauf lieferten die Altpositionen −752,35 USDT brutto, BTC +385,29 und Kosten −43,81. Die größten negativen Tickerbeiträge waren APT und STX mit jeweils rund −175 USDT. Die Rechnung ohne beste Wochen setzt die betreffenden Netto-Wochenfaktoren nachträglich auf eins. Sie ist keine handelbare Variante. Ohne die drei größten Gewinnwochen bleiben TTF135 1690,04 USDT und dem Top-100-Lauf 373,78 USDT. Ohne den Kalenderjahresfaktor 2024 bleiben 1739,64 bzw. 619,96 USDT.

TTF205 halbiert das ganze Wochenziel bei positiver BTC-Siebentagesrendite und weniger positiven Coins unter den weiteren 99 gegenüber der Vorwoche. Das betrifft 20 investierte Wochen. Diese zusätzliche Kürzung zum Wochenstart ist unabhängig von der bestehenden täglichen TTF40-Regel. Sie verlangt keinen bereits realisierten Gewinn.

## TTF206–210 · Nettoergebnisse und Prüfung

1000 USDT Spot, keine Hebel oder Cashverzinsung. Maximaler Rückgang ab Start auf Tagesschlussbasis. Modellkosten 7 oder 21 Basispunkte pro Seite, inklusive angenommener Reibung. UTC-Open, alternativ eine Stunde oder einen Tag später bei gleichen Signalen, Schlussverkauf am letzten Close. Keine Orderbuchsimulation.

| Variante | Ende 7 bp | Rückgang | 21 bp | 21 bp + 1 h | 21 bp + 24 h |
|---|---:|---:|---:|---:|---:|
| TTF135 | 3155,56 | −26,39 % | 2879,62 | 2873,00 | 2661,94 |
| Fünf mit Acht-Wochen-Rang | 2723,10 | −27,79 % | 2469,06 | 2617,11 | 2278,26 |
| Top 100 | 589,13 | −48,17 % | 531,15 | 565,35 | 498,13 |
| Top 100 mit Teilschutz | 623,24 | −43,25 % | 563,65 | 610,97 | 530,49 |

Die vier TTF135-Rechnungen stimmen mit #3857 überein. Unabhängige Nachrechnung mit Bisektion bestätigt alle 783 Wochenrenditen der drei weiteren Varianten bei 7 bp. Copilot #3882 bestätigte zwölf Konzentrationsrechnungen. Separater Claude-Auftrag #3881.

## Wiederholung

Im Ordner research/ttf210 mit Python 3.11+ laufen `python -m unittest` und `python audit210.py` ohne Kursarchive. Für den vollständigen Lauf die sechs Cubrik-Tagesdateien gemäß ../ttf30 in data/ bereitstellen. `python backtest.py` lädt öffentliche CMC-Archive und Binance-Vision-Stundenarchive mit curl. Die ersten sechs Märkte verwenden die TTF135-Tageskurse und für den Stundenstress geprüfte Binance-Opens. Weitere Märkte verwenden Binance-Stundenkerzen. Für fehlende USDT-Paare sind HTTP-404-Meldungen möglich. weekly.csv dokumentiert Kandidaten und Rückfälle auf BTC. daily.csv enthält die Kurven zu 7 bp. results.json enthält Kosten, Jahreswerte, Konzentration und Journalprüfsummen. Historische Revisionen und tatsächliche Veröffentlichungslatenz sind nicht unabhängig belegt.
