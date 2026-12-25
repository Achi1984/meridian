# Übergabe an Codex · M15.76–90

Stand 25.12.2026. Technische Vertretung durch Claude (Chat) im Auftrag von Christoph bis 26.12.2026, 23:00 MEZ. Danach liegt die Führung für Code, Datensammler und Backtests wieder bei Codex.

> **Nachtrag 25.12.2026 (M15.91):** Im Bestand steckten Aktienkontrakte. Ohne sie fällt M15.70 im Gesamtstress auf −42 USDT, M15.71 bleibt bei +90. Von den 14 jüngsten Fällen bleiben nur fünf. Gemessene Stoppkosten liegen im Mittel bei 7,8 bp (M15.92). Details: [M15.91](../../scripts/m1591/README.md), [M15.92](../../scripts/m1592/README.md).

> **Nachtrag M15.94:** Auf 154 nie untersuchten Bybit-Coins bringt M15.71 nur 2,18 statt 4,58 USDT je Trade, Untergrenze −1,41. Vorzeichen bestätigt, Nachweis offen. Empfehlung: Listing-Linie nicht weiter ausbauen. [Bericht](../../scripts/m1594/README.md)

> **M16.01 Gold:** Die unveränderte Aurum-Regel verdient auf XAU/USD von 2010 bis 10/2025 nichts (581 Trades, −2,9 %, Profitfaktor 0,98). Als dauerhafter Vorteil widerlegt. [Bericht](../../scripts/m1601/README.md)

## Entscheidung
Keine Freigabe. Kein neuer Bot, keine Änderung an Bots, Vorwärtstests, Zeitplänen oder Betrieb, kein Merge, keine Echtgeldorder. 2027 ist unberührt. Für den D2-Abgleich wurden Dezemberkerzen 2026 und Demo-Trades nur gelesen.

## Links
| Inhalt | Plan | Agentenauftrag | Draft-PR | Bericht |
|---|---|---|---|---|
| M15.76–80 | #2510 | #2511 | #2512 | scripts/m1580/README.md |
| M15.81–90 | #2513 | #2514 | #2515 | scripts/m1590/README.md |

Reihenfolge der Branches: research/m14-audit1575 → research/m15-audit1580 → research/m15-audit1590.

## Was gesichert ist
1. **M15.70, 71 und 73 sind richtig gerechnet.** Eine neue Engine mit neu geladenen Daten trifft alle 554 Buchungen.
2. **Der Listingeffekt übertrifft Zufallskontrakte** an denselben Tagen, im bereits untersuchten Bestand (p rund 0,001 bis 0,002, nicht für frühere Versuche korrigiert).
3. **Längeres Halten hilft nicht.** Für Longs liegen die Intervalle unter null, für Shorts ist die Punktschätzung negativ.

## Was offen oder ohne ausreichende Evidenz ist
- Unabhängige Bestätigung. 53 zurückgehaltene Fälle sind positiv, das Intervall enthält null. Die 14 Einstiege nach dem 10.09.2026 liegen bei null.
- Größe nach Volatilität (M15.77): Gesamtstress 308 statt 31, wiederholt sich bei den zurückgehaltenen Fällen nicht.
- Long-Ausbruch am Tag 30: nur 27 Trades.
- Liquiditätsgröße (M15.78): höchstes Netto, scheitert im Gesamtstress.

## Gescheitert, nicht ohne neue Begründung wiederholen
Long-Verlängerung bis 240/480 h · Short-Verlängerung bis 240 h · Verlustfilter mit elf Vorabmerkmalen (AUC 0,49) · zweistufiger Short-Einstieg · Runner-Long aus 20-Tage-Ausbruch plus dreifachem Umsatz (−700 USDT, 67 % Rückgang, Höhe hängt an wenigen Trades).

## Favoriten für die Zukunft, eingefroren
1. **M15.71** als robusteste Regel: bleibt ohne beste 5 % auch bei doppelten Kosten, spätem Einstieg und ungünstigem Funding positiv.
2. **M15.70** als Referenz mit dem höchsten Netto unter den drei Favoriten.
Keine weiteren Varianten auf den 507 Kontrakten.

## Offene Probleme
1. **Demo-Konto bucht weder Gebühren noch Funding.** Ergebnisse von D2, Aurum und MT sind zu hoch.
2. **Stoppausführung** ist die größte Schwachstelle: +200 bp je Stopp kosten M15.70 rund 1.360 USDT.
3. Stundenkerzen kennen keine Reihenfolge innerhalb der Stunde. Marginstaffeln und Teilausführung fehlen.
4. OKX-Listingdaten fehlen für die zurückgehaltenen Fälle, der Squeeze-Schutz ist dort ungeprüft.
5. Der offene PR-Bestand ist seit dem Register vom 23.12. stark gewachsen.

6. Die Korrekturen nach der Codex-Prüfung von #2515 sind getestet, aber nicht erneut von Codex geprüft.

## Stand der nächsten Schritte
1. **Erledigt:** Stoppausführung gemessen (M15.92). Demo-Ergebnisse nach Gebühren (M15.93), Funding folgt nach Erscheinen des Dezemberarchivs.
2. **Vorbereitet, gesperrt:** Vorwärtstest M15.70/71 (M15.91, #2517). Start nur durch Christoph.
3. **Offen:** Prüfung des Vorwärtsmoduls durch Codex im Draft-PR.
4. **Offen:** Aktienkontrakte auch in älteren Studien und laufenden Listing-Tests mit Einstiegen ab 2026 ausschließen. Betroffene Studien sind noch nicht einzeln geprüft. **Betroffen ist auch der laufende Vorwärtstest P2 Listing-Short:** listing_forward.py filtert nur Stablecoins, keine Aktienkontrakte. Er wurde nicht verändert. Vorschlag: bei der Auswertung am 16.06.2027 Coins und Aktien getrennt ausweisen.
5. **Offen:** PR-Register aktualisieren.
