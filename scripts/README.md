# V12-Forschungsordner

Übersicht, damit keine Untersuchung doppelt gebaut wird. Nur belegt, was im Repo steht. Historische Ergebnisse sind keine Freigabe. Versionsnummern aus README oder Code, nicht vollständig geprüft. Mit [STATUS.md](../STATUS.md) abgleichen.

| Ordner | Versionen | Thema | Ergebnis |
|---|---|---|---|
| [algo_lab/](algo_lab/README.md) | V12.43, V12.49–51, V12.54 | ALGO-Reversal-Papierkonto (Exhaustion-Signal, long) | Ergebnis nicht im Repo |
| [alt240/](alt240/README.md) | V12.73–78 | Reversal über 240 Minuten, drei Vorwärtstests (ENA, ETC, LTC) | Ergebnis nicht im Repo (nur [comparison.csv](alt240/comparison.csv)) |
| [alt_lab/](alt_lab/README.md) | V12.31, V12.36, V12.41–42 | Altcoin-Archivstudie, Top-100-Grundgesamtheit | Ergebnis nicht im Repo |
| [basket96/](basket96/README.md) | V12.91–96 | Reversal-Portfolio und Korbregeln, sechs Monate Binance plus OKX-Kontrolle | [Sechs Monate](basket96/six/RESULTS.md) und [OKX](basket96/okx/RESULTS.md): historisch, corr-Regel 240 Min. am besten (+535,88 netto, Stress +39,99) |
| [corr97/](corr97/README.md) | V12.92, V12.96–97 | Eigenes Korrelationsportfolio (5 Coins) als Paperkonto | Die fünf Coins verloren in allen 15 Jahresvarianten, Details in [lab102](lab102/RESULTS.md) |
| [forward_lab/](forward_lab/README.md) | V12.43–48 | Richtungs- und Zeitvergleich, Versuchsplan #2189 | Ergebnis nicht im Repo |
| [hunter/](hunter/README.md) | V12.30 | BTC-Ereignisstudie (Reversal und Trend nach 0,6-%-Stunde) | [Snapshot](hunter/snapshot.md): Reversal und Trend im frühen und späten Fenster überwiegend netto negativ |
| [icp_lab/](icp_lab/README.md) | V12.49, V12.55–60 | ICP- und ALGO-Reversal, Varianten nach Kosten | [Ergebnisse](icp_lab/RESULTS.md): ICP historisch positiv, beste Variante ohne unabhängige Bestätigung |
| [lab102/](lab102/README.md) | V12.96, V12.98–102 | Zwölf Monate Reversal, Jahresvergleich | [Ergebnisse](lab102/RESULTS.md): alle 15 Varianten der fünf Coins verloren |
| [lab108/](lab108/README.md) | V12.102, V12.105–108 | 24 Monate Reversal nach Kosten, Maker und Queue | [Ergebnisse](lab108/RESULTS.md) |
| [lab114/](lab114/README.md) | V12.26, V12.92, V12.97, V12.103, V12.108–114 | Ursachen der Verluste und Gegenprobe, Vergleich mit zehn Bildern | Berichte nur auf Branch v12-report114, [Stand](lab114/DESK.md): größte Lücke zwischen Forschung und Freigabe |
| [lab120/](lab120/) | V12.114, V12.120 | Winners-Gate und Tagesstudie (Forschungscode ohne README) | Ergebnis nicht im Repo |
| [lab150/](lab150/README.md) | V12.67, V12.146–150 | Isolierte Paper-Experimente, Registrierung #2220 | Ergebnis nicht im Repo (Berichte auf Branch v12-lab150) |
| [lab155/](lab155/) | V12.150–155 | Robustheitsprüfung, ALGO und Trio | ALGO 365 Tage, 2 % Schwelle −310,31 USDT netto, doppelte Kosten −455,09 [v12-lab155](https://github.com/Achi1984/meridian/blob/9277cc924d05ac01655275224e7cf8173a9f9980/Dashboard.md) |
| [lab160/](lab160/) | V12.147–148, V12.155–156, V12.159 | Historischer Vergleich Long- und Short-Regeln | Short fix 365 Tage −84,08 USDT netto, 90 Tage +5,85, bei doppelten Kosten über 90 Tage −20,05 [v12-lab160](https://github.com/Achi1984/meridian/blob/81ceba34add9c43b634d14f9e112c6d425e3c108/Dashboard.md) |
| [lab165/](lab165/) | V12.159, V12.161–162 | Rückblick auf Short-Regeln | Vier historische 30-Tage-Tests, Maker −26,03 USDT netto, Kontrolle −15,94 [v12-lab165](https://github.com/Achi1984/meridian/blob/20cf7bf8cb0fd1942ddfa35b4e1818ab87d7dbc9/Dashboard.md) |
| [lab170/](lab170/) | V12.166, V12.168–170 | Nächtliche Diagnose, Filter und Risiko | 24 Tage bis 21.12.2026 exklusiv, 0 von 5 qualifiziert, 7/7 Störungstests bestanden [v12-lab170](https://github.com/Achi1984/meridian/blob/777fe65c006e53d3bd337a7c31a9f9a74224387c/Dashboard.md) |
| [lab175/](lab175/) | V12.170–173 | Relative Stärke, Tiefe, Fluss, Kandidatenvergleich | 24 Tage bis 21.12.2026 exklusiv, Claude −15,91 USDT netto, Codex −15,41 (je ohne Hürde) [v12-lab175](https://github.com/Achi1984/meridian/blob/a9aa5d884131e6f5eb3dde27c1590446a742d58d/Dashboard.md) |
| [lab180/](lab180/) | V12.173, V12.176–180 | Binance-Panel, Live- und Paper-Vergleich | 365 Tage V12.177, Volumen + Buch + OI −45,31 USDT netto, Gegenrichtung −20,07 [v12-lab180](https://github.com/Achi1984/meridian/blob/e15f7613acd46d2f8a044e4966fbf520646be652/annual.md), [20 Märkte](https://github.com/Achi1984/meridian/blob/e15f7613acd46d2f8a044e4966fbf520646be652/twenty.md) 24 Tage, früher Ausstieg −3,83 USDT netto |
| [lab84/](lab84/README.md) | V12.79–80 | Abhängigkeit vom besten Einzeltag | [Ergebnisse](lab84/RESULTS.md): 480 Min. fällt ohne besten Tag bei doppelten Kosten ins Minus, keine Umstellung ohne Vorwärtstest |
| [lab90/](lab90/) | V12.88 | Haltedauer und Abhängigkeit von Einzelgewinnen | [Ergebnisse](lab90/RESULTS.md): historischer Vergleich ohne unabhängige Bestätigung |
| [maker108/](maker108/README.md) | V12.101, V12.103 | Eigenständiger Maker-Vorwärtstest, 5.000 USDT | Ergebnis nicht im Repo |
| [maker134/](maker134/README.md) | V12.103, V12.134 | Passives Repricing, gepaarter Offline-Schatten (#2212) | Ergebnis nicht im Repo |
| [maker135/](maker135/README.md) | V12.103, V12.135 | Offline-Wiederholung einer festgelegten Entscheidung | Ergebnis nicht im Repo |
| [maker136/](maker136/README.md) | V12.103, V12.134, V12.136 | Unabhängige Beobachtung des passiven Repricings | Ergebnis nicht im Repo |
| [monitor84/](monitor84/README.md) | V12.73–74, V12.83–87 | Betriebsüberwachung der 13 Reversal-Konten | Kein Forschungsergebnis, nur Betrieb |
| [mr_observe/](mr_observe/README.md) | V12.126 | Stündliche Marktbeobachtung (MR03.1–06), nur lesend | Ergebnis nicht im Repo |
| [mr_paper/](mr_paper/README.md) | V12.126 | Isolierte Paperkonten MR07–10 | Ergebnis nicht im Repo |
| [paper133/](paper133/README.md) | V12.133 (nennt u. a. V12.49–128) | Schreibgeschützte Prüfung von 21 Paper-Zuständen (#2209) | Ergebnis nicht im Repo |
| [phase132/](phase132/) | V12.126–128 | Tägliches Paperkonto, entspricht V12.126 | Ergebnis nicht im Repo |
| [phase_lab/](phase_lab/README.md) | V12.26 | BTC-Archivauswertung (Phase, Liquidität), keine Freigabe | [Snapshot](phase_lab/snapshot.md): gemischt, nur Stichprobe |
| [reversal120/](reversal120/README.md) | V12.55, V12.61–66 | Zwei 120-Minuten-Konten (ALGO, ICP), BTC-Gewichtung und Haltedauer | [Ergebnisse](reversal120/RESULTS.md): historisch, bereits zur Auswahl genutzte Daten |
| [reversal240/](reversal240/README.md) | V12.49, V12.55, V12.61–62, V12.67–72 | Vier Stunden Haltedauer, Gewinnsicherung | [Ergebnisse](reversal240/RESULTS.md): kein unabhängiger Nachweis |
| [reversal480/](reversal480/README.md) | V12.85–87 | Vier 480-Minuten-Konten (ENA, LTC, ICP, ETC) | Ergebnis nicht im Repo |
| [rotation126/](rotation126/README.md) | V12.121–126 | Marktwechsel-Barometer (BTC/Altcoins) | Ergebnis nicht im Repo (Berichte auf Branch v12-report126) |
| [v266/](v266/README.md) | V12.66 | Northflank-Betriebsüberwachung des Scalpers | Kein Forschungsergebnis, nur Betrieb |
| [winners140/](winners140/README.md) | V12.103, V12.126–128, V12.133, V12.136–145 | Winners-Dashboard über 21 V12- und vier MR-Konten | Ergebnis nicht im Repo (Berichte auf Branch v12-winners140) |
| [young120/](young120/) | V12.108, V12.115–116 | Young-Konten, Gates für Risikoregeln (Code ohne README) | Ergebnis nicht im Repo |
