# M14.76–80 · Welche Eigenschaften erklären die OI-Wirkung?

**Entscheidung: Kein zusätzlicher Paperbot.** Die statistische Pause mit Konfliktveto und 4h/8h-Ausstieg bleibt die Vergleichsbasis. Der [Rückblick auf alle 15 vorherigen Blöcke](audit.md) dokumentiert die verworfenen Varianten und Einschränkungen. Plan #2450, unabhängige Berechnung #2451, Ausgangsdaten #2449. Keine Verbindung zu Handelsdiensten. Die Daten enden im November 2026. 2027 ist reserviert.

## M14.76 · Gruppen vor dem Einstieg

Die vier Körbe umfassen 30 Coin-Kontrakte, 2.285 Signale und 1.789 gebuchte Basis-Trades. Die Gruppen werden bei jedem Einstieg neu bestimmt. Die älteste verfügbare 15-Minuten-Kerze des USD-M-Kontrakts ist ein Näherungswert für den Handelsbeginn an dieser Börse. Der Token kann älter sein. Der Umsatz der letzten vier abgeschlossenen Kerzen dient als Liquiditätsmaß. Historische Spreads und Markttiefe liegen für diese Rechnung nicht vor.

| Merkmal | Trennung |
|---|---|
| Kontraktalter | Unter 365 Tagen oder ab 365 Tagen seit erster archivierter Kerze |
| Umsatz | Unter 10 Mio. oder ab 10 Mio. USDT in einer Stunde |
| Volatilität | Unter 5 % oder ab 5 % als Wurzel der Summe von 96 quadrierten 15-Minuten-Logrenditen |

Nur ENA und WLD lieferten Einstiege vor dem ersten Jahrestag. Von 93 solchen Basis-Trades sperrte die ursprüngliche OI-Regel 23. Diese erzielten +264,01 USDT. Der beste betroffene Trade je Coin steuerte +88,60 bzw. +180,45 USDT bei. Ohne diese beiden Beiträge verbleiben rund −5 USDT. Die Konzentration ist eine nachträgliche Diagnose. Die 23 Trades erklären nur den direkten Effekt, da freie Plätze auch andere Trades verändern.

[Gruppen](groups.csv) enthält Einzelmerkmale und die acht Kombinationen. Die Zeilen überlappen sich. blocked_net bezieht sich auf die gesperrten Basis-Trades vor Nachrückern. [Beiträge nach Coin und Alter](age_coins.csv) enthält zusätzlich die tatsächlichen Kontobeiträge bei 7 bp.

## M14.77–78 · Netto nach Kosten

| Korb | Basis | OI immer | OI erst ab 365 Tagen | OI bei allen drei Merkmalen | Dynamische Größe |
|---|---:|---:|---:|---:|---:|
| old · 12 Coins | 1.019,63 | 1.867,81 | 2.237,55 | 1.313,55 | 1.073,30 |
| new · 6 Coins | 819,38 | 712,77 | 712,77 | 555,28 | 633,51 |
| extra · 6 Coins | 354,80 | −232,66 | −232,66 | 366,52 | 143,26 |
| fresh · 6 Coins | 586,98 | 534,05 | 534,05 | 560,75 | 258,34 |

USDT, jeweils 5.000 Startkapital inklusive 1.000 Reserve, vier Plätze mit maximal je 1.000. Kosten 7 Basispunkte pro Seite inklusive modellierter Slippage, Funding separat. old und new ab Januar 2023, extra und fresh ab Januar 2025, alle bis November 2026. Die Körbe teilen Marktphasen.

Die OI-Regel sperrt bei positivem zuletzt vor Einstieg im Monat abgerechnetem Funding und unverändertem oder fallendem Open Interest von 65 bis fünf Minuten vor Einstieg. Ungültige OI-Paare lösen keine Sperre aus. mature, liquid und calm wenden diese Regel jeweils nur bei älteren, umsatzstarken bzw. weniger volatilen Kontrakten an. Der vorab priorisierte Vergleich joint verlangt alle drei Merkmale. Die Nettodifferenzen zur Basis betragen +293,92 / −264,10 / +11,72 / −26,23 USDT. Nur im ersten Korb sinkt zugleich der maximale Rückgang. In fresh erfüllen nur fünf Basis-Trades alle Merkmale.

size halbiert die Zielgröße auf 500 USDT bei mindestens zwei Warnungen aus OI-Sperrsignal, nicht positiver BTC-Tagesrendite und Coin-Volatilität ab 5 %. Der maximale Rückgang sinkt in allen vier Körben, von 20,82 auf 17,31 %, 14,87 auf 9,89 %, 10,44 auf 10,26 % und 12,25 auf 10,50 %. Der nominale Ertrag sinkt in drei Körben. Die geringere Exposition erklärt möglicherweise einen Teil des Risikorückgangs.

## M14.79–80 · Belastbarkeit und Audit

| Modellkosten pro Seite | Positiv | Ohne beste 2 Coins | Ohne beste 5 Wochen | Beide Ausschlüsse |
|---|---:|---:|---:|---:|
| 7 bp | 25/28 | 12/28 | 2/28 | 0/28 |
| 14 bp | 18/28 | 4/28 | 0/28 | 0/28 |

Je Variante werden die beiden Coins und fünf ISO-Einstiegswochen mit dem höchsten Nettoergebnis auf dem ursprünglichen Pfad ermittelt. Der gemeinsame Abzug entfernt Überschneidungen einmal. Keine Neubelegung. Das ist ein Konzentrationstest, keine Prognose. Beispiel old/mature bei 7 bp: +999,94 ohne ENA und LINK, +518,31 ohne die besten Wochen und −475,09 bei gemeinsamer Entfernung.

[Entscheidungstabelle](screen.csv) prüft je Regel, ob in mindestens drei Körben bei 7 und 14 bp der Nettogewinn gegenüber der Basis steigt und der maximale Rückgang bei 7 bp nicht steigt. Zusätzlich muss der gemeinsame Stress bei 7 bp in mindestens drei Körben positiv sein. Keine Regel besteht. Es gab keine nachträgliche Schwellenanpassung. Die 28 Konten sind keine unabhängigen Versuche. Ältere Befunde waren bekannt. Archivlücken, monatliche Auswahl, fehlende Intrabar-Ausführungen und Mehrfachtests begrenzen die Aussagekraft.

[Ergebnisse](results.csv) nennt die ausgeschlossenen Coins und Wochen. p05 und p95 sind Perzentile der Netto-Differenz zur Basis aus 10.000 gepaarten Ziehungen zirkulärer Vierwochenblöcke bei 7 bp mit Seed 2455. Keine Neuberechnung der Kontopfade. [Wochenbeiträge](weekly.csv) enthalten je 206 oder 101 Wochen inklusive Randwochen.

## Reproduktion

Python 3.11+, Archive gemäß ../m1475/README.md. Aus diesem Verzeichnis starten. first.csv enthält die 30 archivierten Startzeitpunkte samt Prüfsummen. Der einmalige Abruf über first80.py erfolgte separat auf research/m14-source80. Für eine neue Erhebung first80.py in einem separaten Arbeitsverzeichnis ausführen.

    python run80.py ../m1440/raw ../m1415/raw ../m1440/separate/raw ../m1465/raw ../m1475/raw
    python check80.py
    python -m unittest discover
    python -m unittest discover -s check1480

Die Referenz prüft das gemeinsame Veto und die Halbierung je Signal. Der Replay gleicht beide historischen Kontrollkonten je Woche und Kostensatz mit M14.75 ab. check80.py prüft 104 Kontoreihen einschließlich der Vorversion.
