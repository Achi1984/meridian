# Meridian · Strategieprüfung am 1. Jänner 2027

**Entscheidung #3439** · iOS pausiert. MT und ALGO 120 zuerst prüfen. RE81 ist die Renditereferenz, RE134 die defensive Alternative. Noch kein Nachweis für eine neue Aktivierung.

## Übergabe

main 15feb1c02efd4a42205fb32ac414a1ac84a55bb7 enthält #3406, den internen Release-Verweis für Build 37 mit Paper-Cockpit und BTC-Widget. Keine neue Apple-Prüfung. Spätere iOS-Entwürfe #3412, #3420, #3428 und #3436 bleiben erhalten. Letzter Stand 913fe3c3b8643ce81cbc16f54862c430c87c8ef0 zeigt bis zu 60 flüchtige Risikopunkte. Depotvergleich gegen BTC enthält Ein- und Auszahlungen. Bei Wiederaufnahme zuerst Zahlungsflüsse trennen. Keine Signierung oder Veröffentlichung.

QF131–140 auf main. #3413, #3421, #3429 und #3437 sind separate offene Forschungsstände. [QF171–180](https://github.com/Achi1984/meridian/pull/3437) hat nur ein technisches WLD-Paar mit 141 Kontrakten, früh minus spät −0,18345 USDT vor Funding. Keine Grundlage für eine Ausstiegsänderung. M19.183 und geschützte Studien bleiben unverändert.

## Was die Inventur abdeckt

[314 IDs](inventory.csv) aus [316 Zeilen vom 30.12.](../paper-inventory-2026-12-30/variants.csv). Zwei BTC-Kontrollen doppelt. 201 IDs mit usable=True. Keine 314 unabhängigen Strategien. Vergleiche, Schatten und Konten überschneiden sich. Nicht alle historischen PRs oder externen Demos sind im Register enthalten. Die folgenden Einzelprüfungen aktualisieren den Befund, ohne den alten Datenstand umzuschreiben.

| Erste Einordnung | IDs |
|---|---:|
| Forschungsarchiv | 8 |
| BTC original und quartile als abhängige Kontrollen zurückgestellt | 2 |
| Geschützt | 7 |
| Beleg prüfen | 107 |
| Ohne Abschluss | 14 |
| Netto höchstens null, kein hinreichender Stoppbeleg | 128 |
| Positiv, ohne drei größte Gewinne höchstens null | 41 |
| Positiv, Top 3 offen | 5 |
| Positiver Rest | 2 |

Die letzten beiden positiven Restwerte waren ALGO 120 und OKX Fib 15m mit nur 0,11 USDC Rest bei 26 Abschlüssen. Ein Konzentrationstest ist kein Signifikanztest. Trendstrategien können auf einzelne große Gewinne angewiesen sein.

## Forschungsarchiv mit aktueller Gegenprobe

Kein weiteres Tuning dieser acht Varianten. Archivierung gilt der Forschung. Keine Veränderung an Orders, Datensammlern oder Konten. Bei neuen belastbaren Ausführungsdaten neu entscheiden.

| Strategie | Abschlüsse | USDT | Basis |
|---|---:|---:|---|
| [Maker108](https://github.com/Achi1984/meridian/blob/15b6730798bf07bd9a2f9090cb17afe5272eeecb/state.json) | 41 | −102,83 | inkl. 1 offener Position, Start 5.000 |
| [Winners140](https://github.com/Achi1984/meridian/blob/14817275b9e10c8fc4e975de2c251e00eda15346/maker136.json) | 48 | −114,36 | inkl. 2 offener Positionen, Start 5.000 |
| Runner | 109 | −34,21 | geschlossen |
| Breadth original | 93 | −43,49 | geschlossen |
| Breadth ohne USD-Pegs | 93 | −50,80 | geschlossen |
| Early | 58 | −53,85 | geschlossen, Stoppquittung in STATUS |
| Stable A / B | je 80 | −52,70 / −60,00 | geschlossen, [beide gestoppt](../paper-review-2026-12-30/README.md) |

[Runner-Daten](https://github.com/Achi1984/meridian/tree/98324cd51100efdfd36958ce870938c0ffd7e8e3) aus top100-runner-paper.json, top100-runner-breadth.json und top100-runner-early-state.json, Summe closed.netPnlUSDT. Runner und beide negativen Breadth-Arme mit je fünf offenen Positionen. Separater kombinierter Breadth-Filter bei 61 Abschlüssen +15,06 USDT, ohne Top 3 −22,89. Keine Addition über Konten.

## Prioritäten

1. **MT** · [Marktmatrix #2260](https://github.com/Achi1984/meridian/blob/64a66e28b49f3eb52780b0e3347e3c38deb75e19/docs/research/strategie-markt-matrix.md) meldet historisch 5,2 und 7,5 % pro Jahr in zwei Abschnitten, 5,0 % bei doppelten Handelskosten über den Gesamtlauf. Finanzierung, Funding, Öl-Rollen und fehlendes EWY der Demo zuerst abstimmen. Aurum separat nach Instrumenten prüfen, XAU +20,5 % und PAXG −13,8 % stammen aus verschiedenen Zeiträumen. D2 nicht auf zusätzliche Märkte ausweiten.
2. **Krypto** · Je 1.000 USDT Start, keine offenen Positionen in diesen drei Snapshots am 01.01. ALGO bis 08:30 UTC, WLD um 08:42 UTC. [120](https://github.com/Achi1984/meridian/blob/3babd4ecf81508c3c5a79cd6801a0662f4bc2bd8/state.json) +68,42 bei neun Abschlüssen, [240](https://github.com/Achi1984/meridian/blob/426e24bcbf16ab7156b90a8e16c178efdfb5e8db/state.json) +41,70 bei acht. Ohne die drei größten Gewinne +8,70 und −23,38. [TS51](https://github.com/Achi1984/meridian/pull/3278) zeigt acht gemeinsame Einstiege, bei doppelten Ausführungskosten ohne Top 3 nur +0,29 für 120. [TS61](https://github.com/Achi1984/meridian/pull/3292) findet alle 39 früheren Einstiege vor Protokollierung. Nächster Nachweis nur mit voller handelbarer Größe nach Signalempfang und gemeinsamen vollständigen Wochen. [WLD](https://github.com/Achi1984/meridian/blob/98324cd51100efdfd36958ce870938c0ffd7e8e3/wld-breakout-forward.json) aus 25 Ledger-Nettoergebnissen +7,74, ohne Top 3 −9,65, doppelte Gebühren und Slippage +1,24 bei gleichem Funding.
3. **Residual Momentum** · #3278 zeigt 1.637,80 USD aus 1.000, ohne fünf beste Wochen 630,96. Keine weitere Parametersuche. [RE134](https://github.com/Achi1984/meridian/pull/3348) bleibt als Risikovergleich. Im jüngeren Kostenstress endet es 6,10 USD hinter der festen Quote mit separatem Cash-Teil.

## Externer Nachbau

[AQR](https://www.aqr.com/Insights/Research/Journal-Article/A-Century-of-Evidence-on-Trend-Following-Investing) untersucht langfristige Trendfolge über mehrere Märkte. [Faber](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=962461) und [QuantConnect](https://www.quantconnect.com/forum/discussion/992/strategy-help-combining-market-timing-and-momentum-within-a-diversified-portfolio/) liefern eine einfache Monatsregel. [r/algotrading](https://www.reddit.com/r/algotrading/comments/1uz2fpi/) diskutiert Fehlsignale in Seitwärtsphasen. Foren liefern Hypothesen, keine geprüften Renditen.

[Vorabplan](PLAN.md) in e388257, [24 Pfade](comparison.csv). SMA10 auf der RE81-Modellkurve aus SPY, QQQ und GLD statt Einzelprüfungen im Fünf-Märkte-Original. Keine handelbaren ETF-Einzelfills. Cash unverzinst, Steuern nicht separat berücksichtigt. Rendite p.a. und maximaler Rückgang im Basisfall mit einem Tag Verzögerung.

| Zeitraum | RE81 | SMA10 | RE134 |
|---|---:|---:|---:|
| 30.10.2015–31.12.2019 | 12,20 / 13,46 % | 11,00 / 7,67 % | 10,57 / 5,59 % |
| 30.10.2020–30.11.2026 | 15,10 / 23,08 % | 15,17 / 17,83 % | 9,33 / 8,87 % |

**SMA10 ins Forschungsarchiv.** Nur einmal in acht abhängigen Fällen höherer Endwert als RE81, achtmal geringerer Rückgang. Der jüngste Basisvorsprung von 8,98 USD dreht bei zwei Tagen auf −18,65 USD. Kein weltweiter Sieger ableitbar. RE81 trägt deutlich mehr Risiko als RE134. Bekannte Historie, keine neue unabhängige Bestätigung.

## Wiederholung

Python mit pandas und numpy. Datei daily.csv.gz aus [TS61](https://github.com/Achi1984/meridian/blob/ebcc356fabcc8023e0045d1e49bb78a7d7af654f/research/ts61/daily.csv.gz) unverändert in diesen Ordner legen. Dann `python -m unittest -v` und `python audit.py ../paper-inventory-2026-12-30/variants.csv daily.csv.gz`. Beide Eingaben werden per SHA-256 geprüft. Vier lokale Tests bestanden. Unabhängige Stückzahlrechnung bestätigt 24 Endwerte, Rückgänge und Jahresrenditen auf sechs Dezimalstellen. Die verlinkten Einzelprüfungen und Literaturwerte sind getrennt von den beiden generierten Tabellen.
