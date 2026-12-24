# M14.71–75 · Warum die OI-Sperre je Korb anders wirkt

Vorabplan #2447, Referenzprüfung #2448, Kontrollen aus #2446. Reine Long-Simulation bis einschließlich November 2026. Keine Verbindung zu Handelsdiensten. 2027 bleibt gesperrt.

## Entscheidung

Keine der neuen Regeln rechtfertigt eine allgemeine Umstellung. Das Verhältnis von OI-Änderung zu Volumen sperrt nur 23 von 2.285 Kandidaten und verbessert keinen Korb. Die Halbierung reduziert den maximalen Rückgang in drei Körben und erhöht den Ertrag nur im ersten. Die frühere Vollsperre ist im ersten Korb weiterhin am stärksten, doch ihre Wirkung konzentriert sich auf wenige Coins und Jahre.

| Korb | Zeitraum | Basis | Vollsperre | Relativ | Halbe Größe | Max. Rückgang Basis → halb |
|---|---|---:|---:|---:|---:|---:|
| old · 12 | 2023 bis Nov 2026 | 1.019,63 | 1.867,81 | 837,38 | 1.408,06 | 20,82 → 15,75 % |
| new · 6 | 2023 bis Nov 2026 | 819,38 | 712,77 | 778,21 | 769,04 | 14,87 → 11,52 % |
| extra · 6 | 2025 bis Nov 2026 | 354,80 | −232,66 | 309,39 | 89,93 | 10,44 → 10,88 % |
| fresh · 6 | 2025 bis Nov 2026 | 586,98 | 534,05 | 586,98 | 523,23 | 12,25 → 10,55 % |

Netto in USDT bei 7 Basispunkten je Seite. Beträge und Differenzen werden separat gerundet. Die Konten laufen unabhängig, die Marktzeiträume überschneiden sich.

### M14.71 · Beitragszerlegung

Die Vollsperre entfernt Long-Signale bei unverändertem oder fallendem Open Interest und positivem zuletzt vor dem Einstieg im Monat abgerechnetem Funding. Die Differenz zur Basis bei 7 bp setzt sich aus vier Beiträgen zusammen.

| Korb | Direkt vermieden, netto | Sonstige entfallene Trades | Nachrücker | Geänderte Beträge | Gesamteffekt |
|---|---:|---:|---:|---:|---:|
| old | +743,89 | 0 | +87,79 | +16,51 | +848,19 |
| new | −100,67 | 0 | −5,93 | 0 | −106,60 |
| extra | −529,74 | 0 | −57,71 | 0 | −587,46 |
| fresh | −127,50 | 0 | +74,56 | 0 | −52,94 |

Im ersten Korb stehen 3.595,54 vermiedene Verluste 2.851,65 entgangenen Gewinnen gegenüber. ICP und SOL liefern zusammen +631,42 USDT bzw. 74,4 % des gesamten Mehrertrags. Bei ICP stammen +301,56 allein aus 2024. ARB und SUI tragen im dritten Korb zusammen −472,09 bei. Im vierten Korb wechselt der Beitrag von CRV von −466,34 in 2025 auf +129,40 bis November 2026. Das sind beobachtete Beiträge im Portfolio. Ein Weglassen dieser Coins hätte die verfügbaren Plätze und die Marktbreite verändert.

coins.csv zerlegt die Vollsperre je Coin und UTC-Einstiegsjahr, ratio_coins.csv die relative Regel. all ist die Summe der Jahre. relative_net ist der Basisgewinn der relativ gesperrten Trades, kein weiterer Summand. bridge.csv enthält absolute Verlustvermeidung und entgangenen Gewinn sowie die Kontrollsumme nach Abzug der beiden betragsmäßig größten Beiträge ohne Neubelegung. Bei null Unterschied ist die Reihenfolge der Coins bedeutungslos.

### M14.72 · OI relativ zum Volumen

Die primäre Regel relative verlangt positives Funding und (OI fünf Minuten vor Einstieg minus OI 65 Minuten vor Einstieg) geteilt durch die Summe der Basisvolumina der vier letzten abgeschlossenen 15-Minuten-Kerzen ≤ −0,10. Die Fenster überlappen 55 Minuten. Die Schwelle bezieht sich auf das gehandelte Volumen, nicht auf den vorherigen OI-Bestand. Ungültige OI-Paare lösen keine Sperre aus. Fehlendes oder nicht positives Volumen verhindert die relative Sperre.

Von 23 betroffenen Signalen waren 20 Basis-Trades. Im ersten Korb kostete die Sperre direkt 43,03 USDT. Durch veränderte Belegung entfielen zusätzlich 231,83 USDT, Nachrücker lieferten 92,26 und Größenänderungen 0,36. Im vierten Korb trat die Bedingung nie ein. Die identische Kontokurve ist dort keine Bestätigung der Regel. Die Schwelle blieb unverändert.

### M14.73–75 · Phase, Positionsgröße und Gegenprobe

up und down wenden die ursprüngliche Vollsperre nur bei positiver bzw. nicht positiver BTC-Rendite über die vorangegangenen 24 Stunden an. up verbessert old und new, verschlechtert extra und fresh. down verbessert old und fresh. Die Phase ist ein einzelnes vorab bekanntes Merkmal. segments.csv beschreibt Kandidaten und ursprüngliche Basis-Trades nach Phase und Gruppe. strong erfüllt die relative Sperre, mild nur die Vollsperre, other keine, unknown hat unvollständige Daten.

half setzt das Ziel bei Vollsperrsignal auf 500 statt 1.000 USDT. Der Platz bleibt belegt. Bei doppelten Kosten beträgt das Netto 413,80 / 297,07 / −244,97 / 217,46 USDT in Tabellenreihenfolge. Ohne die fünf besten Wochen wird half in allen vier Körben schon bei normalen Kosten negativ.

Die Gegenprobe fresh umfasst TRX, CRV, RUNE, INJ, SAND und GALA mit 138 vollständigen Coin-Monaten. 446 rohe Long-Signale ergeben nach Konflikt- und Pausenprüfung 315 Kandidaten und 259 gebuchte Basis-Trades. Die Pausen beginnen im Januar 2025 mit leerer Historie und verwenden ausschließlich frühere Monate des eigenen Korbs. Neue Coins liefern eine Querschnittsprüfung, keinen unabhängigen zukünftigen Test.

## Modell und Reproduktion

Je Konto 5.000 USDT einschließlich 1.000 Reserve, vier Plätze mit maximal je 1.000, Korrelation und Ausstieg nach 4h/8h wie M14.70. Kosten 7 bzw. 14 bp je Seite einschließlich modellierter Slippage, Funding separat. Bewertung an Viertelstundenöffnungen. Keine Mindestlots, Intrabar-Ausführungen oder Orderbuchtiefe. Monatsauswahl und bekannte Historie begrenzen die Aussagekraft.

results.csv enthält Nettoergebnisse, maximale Rückgänge, ex5 nach Abzug der fünf stärksten ISO-Einstiegswochen ohne Neuverteilung und Differenzen zur Basis. p05/p95 sind Perzentile aus 10.000 gepaarten Ziehungen zirkulärer Vierwochenblöcke bei 7 bp (Seed 2455). Keine Korrektur für Mehrfachtests. weekly.csv umfasst je 206 oder 101 Wochen inklusive Randwochen. Basis und Vollsperre werden bei beiden Kostensätzen wochenweise mit M14.70 abgeglichen.

Python 3.11+, Archive gemäß ../m1470/README.md. Aus diesem Verzeichnis starten. Nur fetch75.py verwendet das Netz für öffentliche Binance-USD-M-Archive. Der separate Zweig research/m14-source75 diente dem einmaligen Abruf. Die Auswertung nutzt die eingefrorenen Messwerte aus fresh_oi.csv. SHA256 des Manifests der 299 Monatsarchive ist 64814275587f0074bcf45dd2cd4829152d9135b872b0f054e90ffecd631ac730.

    python fetch75.py
    (cd raw && sha256sum -c manifest)
    cmp raw/oi.csv fresh_oi.csv
    python run75.py ../m1440/raw ../m1415/raw ../m1440/separate/raw ../m1465/raw raw
    python -m unittest discover
    python -m unittest discover -s check1475
