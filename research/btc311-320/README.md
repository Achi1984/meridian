# BTC311–320 · Häufung nach BTC-Ausbrüchen

Auf #3904, vorab #3926. Januar bis November 2022–25 als historische Gegenprüfung, 2026 separat als Auswahljahr. Keine neue Signalregel. Die Regeln des Vorwärtstests 2. Januar bis 31. März 2027 aus #3817 bleiben unverändert.

## BTC311–315 · Zeitliche Zuordnung

groups.csv verknüpft die 126 ursprünglichen Signale mit dem letzten bekannten BTC-Ausbruchstag aus BTC300 und der vorzeichenbereinigten Beschleunigung aus BTC310. focus bedeutet bei ALGO Long eine positive Beschleunigung, bei XRP Short eine nicht positive. Für XRP ist das eine schwächer werdende oder unveränderte Abwärtsdynamik. Die beiden Zehntagesrenditen beruhen auf den zum Signal bekannten BTC-Tagesopens. Auch nicht ausgeführte Signale bleiben enthalten.

## BTC316–320 · Konzentration

concentration.csv enthält Anzahl Signale, Anzahl verschiedener Ausbruchstage, höchsten Anteil eines einzelnen Tages und Kehrwert der Summe quadrierter Anteile. Letzterer beschreibt die Häufung, keine Zahl unabhängiger Beobachtungen. Die 24 historischen ALGO-Signale mit Beschleunigung stammen von 17 Ausbruchstagen. Die 16 XRP-Signale mit nachlassender oder gleicher Dynamik stammen von zehn Tagen und nur aus 2022 und 2025. Im Auswahljahr 2026 stammen vier von fünf dieser XRP-Signale von einem Ausbruchstag. Kein neuer Filter. Die Ertragsprüfung folgt in QT760.

Python 3.12 und pandas 2.2.3 im Verzeichnis research/btc311-320.

    python stability320.py
    python -m unittest
    git diff --exit-code -- groups.csv concentration.csv

Alle 24 Gruppenergebnisse mit #3930 bei 00bef3be808df625e632e36700591b01d74086bf geprüft. Optional concentration_ref.py über PYTHONPATH bereitstellen.

    python -c "from stability320 import run; from concentration_ref import concentration; run(concentration)"
