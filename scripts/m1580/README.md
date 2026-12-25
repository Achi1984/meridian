# M15.76–80 · Haltedauer, Positionsgrößen, Abhängigkeiten und Audit

25.12.2026 · Lead Claude (Chat) bis 26.12., 23:00 MEZ · [Vorabplan #2510](https://github.com/Achi1984/meridian/issues/2510) · [Referenz #2511](https://github.com/Achi1984/meridian/issues/2511)

> **Nachtrag 25.12.2026 (M15.91):** Im Bestand steckten Aktienkontrakte. Ohne sie fällt M15.70 im Gesamtstress auf −42 USDT, M15.71 bleibt bei +90. Von den 14 jüngsten Fällen bleiben nur fünf. Gemessene Stoppkosten liegen im Mittel bei 7,8 bp (M15.92). Details: [M15.91](../m1591/README.md), [M15.92](../m1592/README.md).

**M15.80 · Keine Freigabe.** Die Rechnung der drei Favoriten ist bestätigt, der Listingeffekt ist im untersuchten Bestand größer als Zufall und Markt. Die 14 jüngsten Fälle liegen aber bei null. Längeres Halten der Longs schadet. Größe nach Volatilität ist der beste neue Kandidat, der Vorteil gegenüber M15.70 ist statistisch nicht belegt.

| Variante | Trades | Netto USDT | Rückgang | je 1.000 Nominal | Teiljahr 2026 | 14 + 50 bp | Gesamtstress | Ohne beste 5 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M15.70 | 554 | 3.211 | 7,2 % | 23,2 | 139 | 2.710 | 31 | −41 |
| M15.71 Drittel | 554 | 2.565 | 6,8 % | 18,5 | 139 | 2.078 | 157 | 533 |
| M15.73 Drittel nur Short | 554 | 2.839 | 6,6 % | 20,5 | 158 | 2.350 | 130 | 437 |
| M15.76A Long bis 480 h, 10-Tage-Kanal | 549 | 2.374 | 10,2 % | 17,3 | 18 | 1.869 | −140 | −525 |
| M15.76B Long bis 240 h | 551 | 2.563 | 10,3 % | 18,6 | 170 | 2.059 | 9 | −317 |
| M15.77 Größe nach Volatilität | 554 | 3.126 | 7,5 % | 23,6 | 302 | 2.664 | 308 | 56 |
| M15.78 Größe nach Liquidität | 554 | 3.263 | 7,3 % | 26,4 | 165 | 2.813 | −75 | −15 |

## M15.76 · Longs länger halten: widerlegt für diese Regeln
Differenz je Woche A −3,20 USDT (98,33 %: −7,23 bis −0,41), B −2,47 (95 %: −5,36 bis −0,14). Beide Intervalle liegen unter null. Neun ausgeführte Longs liefen in A weiter, kein einziger endete besser als nach 120 Stunden. Fünf fielen auf den Einstieg zurück. Zusätzlich blockierten sie Plätze für Shorts. Evidenz: nur 27 Longs, neun Verlängerungen.

## M15.77 und M15.78 · Größe
Volatilität +0,24 USDT je Woche (−3,72 bis +3,94), Liquidität +1,68 (−1,73 bis +5,46), jeweils auf gleiches Gesamtnominal skaliert. Beide enthalten null. Volatilität ist die einzige der sieben Varianten ohne Teilausstieg, bei der Gesamtstress und Rest ohne beste 5 % beide positiv sind. **Ohne ausreichende Evidenz**, aber als Risikoregel plausibel. Liquidität scheitert im Gesamtstress.

## M15.79 · Listingeffekt oder fallender Altcoin-Markt?
[Zufallskontrolle](random_control.csv), gleiche Termine und Richtung, Tagesopens ohne Stopp, Kosten und Funding, je 250 USDT.

| Gruppe | Fälle | Regel je Fall | Zufälliger Kontrakt | p |
|---|---:|---:|---:|---:|
| Tag 7 Short | 124 | 14,55 | 1,12 | 0,001 |
| Tag 30 Short | 476 | 4,17 | 0,87 | 0,002 |
| Tag 30 Ausbruch Long | 31 | 21,62 | −4,62 | 0,001 |

Vom Netto der M15.70 erklärt der gleich gewichtete Altcoin-Index 388 USDT, 2.823 bleiben (95 % je Woche: 3,66 bis 18,66). Die p-Werte sind nicht für die vielen früheren Versuche korrigiert und betreffen denselben Bestand, der die Regel hervorgebracht hat. Ohne 2025 bleiben 1.450, ohne die besten zehn Coins 1.446. In BTC-Abwärtsphasen ist der marktbereinigte Beitrag negativ (−241). [Beiträge](contributions.csv) · [Auslassungen](leave_out.csv)

## M15.80 · Audit
1. **Engine.** Neu geschrieben, eigene Datenabfrage bei Binance. Alle 554 Buchungen von 70, 71 und 73 stimmen in Zeitpunkt, Grund und Betrag überein. [Abgleich](audit_engine.csv)
2. **Zurückgehaltene Fälle** außerhalb der 507 Kontrakte, ohne Squeeze-Schutz. [Tabelle](held_back.csv)

| Auswahl | Regel | Trades | Netto | Mittel je Trade | 95 % | Ohne beste 5 % |
|---|---|---:|---:|---:|---:|---:|
| 507 Kontrakte | M15.70 | 551 | 2.899 | 5,26 | 2,01 bis 8,65 | −285 |
| Zurückgehalten | M15.70 | 53 | 570 | 10,75 | −2,72 bis 26,45 | 28 |
| Zurückgehalten | M15.71 | 53 | 320 | 6,03 | −3,57 bis 16,64 | −2 |
| Zurückgehalten | M15.73 | 53 | 437 | 8,25 | −3,36 bis 22,19 | −2 |
| davon nach 10.09.2026 | M15.70 | 14 | 9 | 0,65 | −13,86 bis 16,46 | −49 |

Das Vorzeichen bestätigt sich, die Untergrenze nicht. Das zerstreut den Verdacht, dass allein die Auswahl nach späterer Datenverfügbarkeit den Gewinn erzeugt. Es ist keine unabhängige Bestätigung: M15.47 hat diese Fälle als einfache Shorts bereits gesehen.
3. **Mehrfachversuche.** Der Bestand trägt inzwischen weit über hundert Kontoläufe. Jede knapp positive Zahl, auch der Gesamtstress von M15.70 (31 USDT), ist als Auswahlergebnis zu lesen.

## Reproduktion
Python 3.11+, NumPy, pandas. `fetch80.py ZIEL.jsonl.gz` lädt öffentliche Archive. Tagesdaten days0–7.csv laut scripts/m13/risk/README.md.

    python audit80.py TAGE raw1580.jsonl.gz
    python run80.py TAGE raw1580.jsonl.gz
    python -m unittest test_engine80
    python -m unittest check1580.test_reference

**Codex-Prüfung.** Zwei Hinweise umgesetzt: übersprungene Fundingabrechnungen gelten als unbekannt statt null, Datenlücken nach Stunde 120 werden in zeitlicher Folge geprüft. Alle Ergebnisse blieben identisch.

Grenzen: Stundenkerzen ohne Reihenfolge innerhalb der Stunde, Stopp stets vor günstigem Verlauf, keine Marginstaffeln, keine Teilausführung.
