# M15.94 · M15.71 an 154 Coins, die wir nie untersucht hatten

25.12.2026 · Lead Claude (Chat) · [Vorabplan #2520](https://github.com/Achi1984/meridian/issues/2520), veröffentlicht vor der Auswertung. Eine einzige Auswertung, keine Anpassung danach.

**Ergebnis: Vorzeichen bestätigt, Nachweis offen.** Auf neuen Coins verdient die Regel nur knapp halb so viel je Trade wie im Backtest. Keine Freigabe.

| | Bekannter Bestand (nur Coins) | Neue Bybit-Coins |
|---|---:|---:|
| Trades | 544 | 195 |
| Netto M15.71 | 2.493 | 426 |
| Mittel je Trade | 4,58 | **2,18** |
| Einseitige 95-%-Untergrenze | | **−1,41** |
| Rückgang | 6,8 % | 7,2 % |
| Ohne beste 5 % | 460 | −187 |

Beträge in USDT, 5.000 USDT Startkapital, 250 je Trade.

| Prüfung | Netto | Mittel | Untergrenze |
|---|---:|---:|---:|
| Doppelte Kosten | 391 | 2,01 | −1,57 |
| 50 bp je Stopp | 302 | 1,55 | −2,08 |
| Funding 5 USDT je Trade | **−341** | −1,75 | −5,32 |
| Ohne Fundingabzug | 634 | 3,25 | −0,32 |
| M15.70 | 312 | 1,60 | −2,97 |
| Nur Tag 7 (45) | 229 | 5,10 | −2,62 |
| Nur Tag 30 Short (143) | 278 | 1,94 | −2,68 |
| Nur Tag 30 Long (7) | −81 | −11,61 | −27,39 |

[Alle Werte](results.csv) · [Signale](signals.csv) · [Buchungen](ledger_71.csv). Einzelgruppen haben keine Entscheidungskraft.

## Was das bedeutet
- **Der Backtest überschätzt.** Der wahrscheinlichste Grund ist die Auswahl aus vielen Varianten auf denselben Coins. Unterschiede zwischen den Börsen und die Fundingpauschale können ebenfalls beitragen, das ist hier nicht trennbar.
- **M15.70 ist nicht besser als M15.71.** Der Long-Ausbruch verlor in sieben Fällen. Zu wenig für ein Urteil, aber keine Stütze.
- **Der Ertrag wäre klein.** Beim heutigen Tempo von rund 55 Signalen im Jahr ergäben 2,18 USDT je Trade etwa 120 USDT im Jahr auf 5.000 USDT, also gut 2 %. Hochrechnung ohne Garantie.
- **Der Vorwärtstest kann das nicht klären.** Bei diesem Mittel wären rund 1.090 Trades nötig, bis Ende 2028 sind etwa 110 zu erwarten.

**Empfehlung:** Die Listing-Linie nicht weiter ausbauen. Der Vorwärtstest M15.91 bleibt eine kostenlose Beobachtung, falls Christoph ihn freigibt.

## Grenzen
- Bybit-Funding fehlt. Der Abzug von 1,02 (Short) und 2,39 USDT (Long) ist eine Annahme. Kleine Coins können teurer sein, bei 5 USDT je Trade kippt das Ergebnis.
- Kein Squeeze-Schutz, weil offenes Interesse fehlt.
- Der Rückgang ist ohne Fundingabzug gerechnet.
- Die Coins teilen Marktphasen mit dem bekannten Bestand. Neu sind die Coins, nicht der Zeitraum.
- Ein gleicher Coin unter anderem Kürzel kann trotz Prüfung enthalten sein.

    python fetch94.py raw1594.jsonl.gz
    python run94.py raw1594.jsonl.gz
    python -m unittest test94

**Codex-Prüfung.** Zwei Hinweise umgesetzt: Stille Stunden übernehmen nur noch einen schon bekannten Kurs, und Gruppen unter acht Wochen bekommen kein Intervall mehr. Neurechnung mit unveränderten Regeln: Alle Ergebnisse blieben identisch, nur das Scheinintervall für 2021 entfällt. Die Korrekturen hat Codex nicht erneut geprüft.
