# Meridian M13.51–55 · Abschlussprüfung vom 24.12.2026

**Keine Freigabe für einen neuen Paperbot.** Die Funding-Halbierung ist der ertragreichste historische Kandidat. Der statistische Nachweis auf Kontoebene fehlt. Die Handelsfenster und das Listingalter auf OKX passen nur in einem der 16 untersuchten Fälle nach derselben Kalendertagsregel zusammen. Auch dort gibt es keine Bestätigung der tatsächlichen Ausführung.

[Vorabplan #2375](https://github.com/Achi1984/meridian/issues/2375) auf #2374. Historische Diagnose der bestehenden Simulationen, 01.12.2021 bis 30.11.2026 UTC, je 1.000 USDT Startkapital. Keine neue Strategie, kein Tuning. 2027 ist reserviert. Bestehende Konten und Zeitpläne bleiben unberührt.

## M13.51 · Woher kommt der Gewinnunterschied?

Die Funding-Variante erreichte netto +283,19 USDT gegenüber +250,76 USDT für die Basis. Der Unterschied von +32,43 USDT enthält +14,69 USDT durch später abweichende Positionsgrößen. Für den direkten Vergleich wurden beide Ausstiege auf die ursprüngliche Basisgröße gerechnet.

| Beitrag aus 16 Halbierungen | USDT |
|---|---:|
| Weniger spätere Fundingbelastung | +10,7905 |
| Unterschiedliche Rückkaufkurse | +6,9356 |
| Geringere Ausführungskosten | +0,0069 |
| **Direkter Vorteil** | **+17,7330** |

Zwölf Eingriffe verbesserten das Ergebnis, vier verschlechterten es. Sieben Trades endeten später am Stopp. Auf diese entfielen +23,18 USDT. Die neun regulär nach 120 Stunden geschlossenen Trades verloren im Vergleich 5,44 USDT. Der spätere Ausstiegsgrund ist zum Signalzeitpunkt unbekannt und dient nur zur Erklärung. Ohne die fünf besten Differenzwochen bleiben +0,13 USDT direkter Vorteil, ohne die fünf besten Einzelfälle −1,66 USDT. Siehe [alle Fälle](interventions.csv) und [Größenzerlegung](../guard50/attribution.csv).

CFG profitierte am meisten (+5,14 USDT). Bei 0G sparte die Halbierung 1,21 USDT Funding, doch der Kurs fiel danach weiter. Insgesamt kostete der frühe Teilrückkauf 6,68 USDT gegenüber der unveränderten Shortposition.

## M13.52 · Zahlungsströme und Handelbarkeit

[1.340 Abschlüsse aus zehn Kontoläufen](cash.csv) wurden anhand der Minutenpfade und Fundingzahlungen nachgerechnet. Das Funding-Konto erzielte im Standardlauf 311,69 USDT Kursgewinn abzüglich 7,79 USDT modellierter Taker-Gebühren, 7,79 USDT Ausführungskosten und 12,92 USDT Funding. Im teureren Lauf bleiben netto 260,46 USDT. Die Gebührenannahme von 5 Basispunkten pro Seite folgt einem [OKX-Beispiel](https://www.okx.com/en-eu/help/okx-x-perps-eea-fees-overview), hinzu kommen 5 bzw. 15 Basispunkte Ausführungskosten. Dies ist ein Binance-Modell mit angenommenen Kosten. Tatsächlicher Kontotarif, OKX-Funding, Konvertierungen und verfügbare EWR-Produkte bleiben unbestätigt.

### Abgleich mit den öffentlichen OKX-Handelsarchiven

Für 54 von 185 Kandidaten und 38 der 138 Einstiege des Funding-Kontos gibt es Trades des gleichnamigen USDT-Swaps in der letzten vollen Stunde vor Einstieg. Bei 131 Kandidaten war die Archivdatei unter dem erwarteten Namen nicht verfügbar (HTTP 404). Das belegt weder fehlenden Handel noch fehlendes Volumen. Es gab keine automatische Zuordnung alternativer Symbole.

Für vier der 16 Halbierungen zeigen die Archive außerdem Aktivität vor dem Teilrückkauf und vor der endgültigen Schließung. Kalenderabstand bedeutet Differenz der UTC-Datumswerte. Die Anteile sind bedingte Schätzungen unter Verwendung der in der [Listingmeldung](contracts.csv) genannten Kontraktgröße und der Nominalwerte aus dem Binance-Modell.

| Symbol | OKX-Start UTC | Einstieg UTC | Abstand in Kalendertagen | Größter Anteil am Vorstundenumsatz über drei Zeitpunkte |
|---|---|---|---:|---:|
| 0G | 22.09.2025 10:30 | 24.09.2025 00:00 | 2 | 0,00136 % |
| HOME | 13.06.2025 10:15 | 17.06.2025 00:00 | 4 | 0,00597 % |
| BNT | 22.12.2020 07:00 | 17.08.2023 00:00 | 968 | 0,00440 % |
| BERA | 06.02.2025 14:00 | 13.02.2025 00:00 | 7 | 0,00132 % |

Alle zwölf modellierten Anteile liegen unter 0,1 %. Nur BERA trifft den siebten Kalendertag nach der Notierung. Seit der Uhrzeit des BERA-Starts waren erst 6 Tage und 10 Stunden vergangen. Die vier gemeinsamen Fälle zusammen ergeben bei gleicher Basisgröße −0,34 USDT direkten Effekt **im ursprünglichen Modell**. Sie sind keine repräsentative Stichprobe für OKX.

Die Archive zeigen Umsätze, keine zum Orderzeitpunkt verfügbare Tiefe. Änderungen der Kontraktgröße seit der Notierung wurden nicht ausgeschlossen. Ein globaler USDT-Swap ist kein Nachweis für ein verfügbares [EWR-X-Perp](https://www.okx.com/en-eu/x-perps). Für die nächste Überprüfung sind produktspezifische Notierungszeiten, historische Zahlungsintervalle, Kontraktwerte, Mindestgrößen, Spreads und ausführbare Tiefe nötig.

Quellen und Belege: [Einstiegsarchiv](prints.csv), [Ausstiegsarchiv](windows.csv), [48 Einzelfenster](capacity.csv), [Abruf 1](https://github.com/Achi1984/meridian/actions/runs/51543501604), [Abruf 2](https://github.com/Achi1984/meridian/actions/runs/51543867119), [Archivformat](https://docs.lrvx.dev/how-to/import-multi-exchange-archives/). Je Fenster gilt die halboffene Stunde vor dem jeweiligen Zeitpunkt. Die Tagesdateien folgen UTC+8. Die Spalte price_contracts ist die Summe aus Preis mal Kontraktzahl, vor der Umrechnung in USDT.

## M13.53 und M13.54 · Verlustgrenzen und Stabilität

[15 Überschreitungen](excess.md) des kombinierten Kontos verursachten 3,99 USDT zusätzlich zum Planrisiko. Hauptursache waren schlechtere Stoppkurse. Die fünf größten Fälle erklären 73,72 % des Mehrverlusts.

[Marktphasen und Zeiträume](phases.md) zeigen eine Abhängigkeit von wenigen Wochen. Bei doppelten Kosten ohne die fünf besten Wochen je Gruppe erzielte das Funding-Konto +13,38 USDT bei leicht fallendem BTC und −8,90 USDT bei leicht steigendem BTC. Beide Gruppen enthalten 69 Trades. Die Gruppen stammen ausschließlich aus dem vorab gewählten Seitwärtsband von ±5 %. Je Gruppe werden andere Wochen entfernt. Die Gruppenwerte lassen sich daher nicht zum Gesamtstresstest addieren. Es wurde kein neuer Phasenfilter gewählt.

## M13.55 · Entscheidung für Meridian 13

| Bereich | Geprüfter Stand und Konsequenz |
|---|---|
| [M13.01–05](../README.md) | Die Gold-Größenregel ist rechnerisch geprüft. Eine durchgängige Brokersperre ist damit nicht belegt. Kein Eingriff in die Ausführung. |
| [M13.06–30](../registry/README.md) | Keines der 21 früheren Konten bestand die statistischen Hürden. Das Tag-7-Signal war ein isolierter Ereignisbefund. |
| [M13.31–40](../seven/README.md) | Die Kontosimulation reduziert die Aussagekraft des Einzelbefunds. Die Basis erreicht nach 98 Vergleichen Holm 0,672. |
| [M13.41–50](../guard50/README.md) | Funding erreicht Holm 0,403 und t 2,524, die Kombination Holm 0,552 und t 2,492. Beide verfehlen Holm ≤ 0,05 und t > 3. Im Extremstress verlieren alle Varianten. |
| M13.51–55 | Die Korrektur über alle 98 vorhandenen Reihen wurde nachgerechnet. Nur die Ereignisreihe 7-flat-short unterschreitet 0,05 (0,0441). Ein profitables, übertragbares OKX-Konto ist damit nicht belegt. |

Der nächste sinnvolle Schritt ist eine getrennte Rekonstruktion des tatsächlich vorgesehenen OKX-Produkts ab seinem eigenen Listingdatum. Keine Optimierung der bisherigen Parameter anhand der Teilgruppen. Die offene Übertragbarkeit und die verfehlten statistischen Kriterien schließen eine Freigabe aus.

### Reproduktion

Python ab 3.10 mit NumPy und pandas. Eingaben aus ../guard50/README.md. Die historischen Archivzusammenfassungen und ihre SHA-256-Werte stehen in prints.csv und windows.csv. Aus evidence55 lokal ausführen.

    python -m unittest
    python -m unittest discover -s independent
    python flows.py
    python reconcile.py
    python excess.py
    python phases.py

[Claude #2376](https://github.com/Achi1984/meridian/issues/2376) prüft die vier Komponenten je Eingriff mit unabhängiger Referenz. Die Codex-Prüfer rechnen die Überschreitungen und BTC-Zuordnung separat nach. Alle Prüfer nutzen dieselbe historische Stichprobe. Für die Offline-Reproduktion sind keine Zugänge nötig. Die optionalen Abrufskripte archive.py und windows.py verarbeiten ausschließlich die eingefrorenen Datumslisten und öffentliche ZIP-Dateien.
