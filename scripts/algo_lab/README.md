# ALGO Reversal · V12.49–54

Separates Papierkonto ab 21.12.2026 07:00 UTC. Zustand nur auf
v12-algo-paper, keine Börsenaufträge, keine Zugangsdaten zur Börse.
Eine Long-Position, Nominalwert höchstens 1.000 USDT bzw. aktueller
realisierter Kontostand. Keine Erhöhung nach Gewinnen. Bei niedrigerem
Kontostand kleinere Positionen. Die früheren Auswertungen und
Schattenvarianten rechnen konstant mit 1.000 USDT je Einstieg.

Die abgeschlossene ALGO-USDT-SWAP-Viertelstunde muss rot schließen,
mindestens 0,5 % unter ihrem Hoch. Hoch mindestens 2 % über dem Open
der vier Kerzen und Volumen mindestens 1,5 × Median der 96 vorherigen.
V12.49 kauft simuliert zum Folge-Open und schließt vier Kerzen später
zum Open. Kein initialer Stop. Die Simulation rechnet erst mit vollständig
geschlossenen Kerzen ab, zeigt also Ereignisse mindestens 15 Minuten
zeitversetzt. Eingangs- und Ausgangskosten je 7 bp, Funding bei bestehender
Position vor Exit und Entry. Equity bewertet offene Positionen zum Schluss
abzüglich modellierter Ausstiegskosten. Cash enthält schon abgebuchte
Einstiegskosten und Funding. Net zählt nur geschlossene Trades.

Der Lauf liest öffentliche OKX-Daten über transfer. Keine Neuanlage
bei fehlendem Zustand. Ohne gültige Daten wird nichts veröffentlicht.
Überlappende 97 Kerzen müssen übereinstimmen. Fehlende Läufe werden
nachgerechnet, bei über 58 Tagen im Abruffenster ist eine separate
Wiederherstellung nötig. STOP in scripts/algo_lab, scripts/v12,
v12-data/output oder v12-algo-paper friert die Auswertung ein. Entfernen
führt zum Nachholen. Ein bereits laufender Job kann zu Ende rechnen.
Nur main veröffentlicht per Fast-forward. Ereignisse liegen unter events/.
Der Neulauf mit unverändertem Datenende erzeugt keinen weiteren Trade.

V12.50 und 53: python3 scripts/algo_lab/research.py final.zip mit dem
Originalartefakt 17409008188. Alle 46 Coins, 42/18 Tage getrennt und
gleiche Signale wie V12.43. Marktphase nach vorheriger BTC-Tagesrendite
ab +1 % aufwärts, bis −1 % abwärts, dazwischen seitwärts. Stunde in Wien.
Je Modell Netto, Stress, Exitgrund, Marktphase, Stunde in comparisons.json.
Keine historische Indexrekonstruktion oder unabhängige Bestätigung.

V12.51/52 vergleichen bei jedem abgeschlossenen Trade eine Gewinnsicherung
auf Kostenbasis und einen Stop 1,5 ATR unter dem Schlusskurs, Aktivierung
jeweils nach +0,5 % am Kerzenschluss. Schlechteres Open bei Kurslücken.
Stress verdoppelt Kosten bei unverändertem Pfad. V12.54 simuliert zusätzlich
passive Einstiege bei striktem Durchhandeln des abgerundeten Signalschlusses
mit 2 bp Einstiegskosten. Fehlende Modelle bedeuten keine simulierte Füllung.
Gesonderte Orderbuchprobe mit 1 s Verzögerung, mindestens 50 % Bid-Anteil
über fünf Stufen und maximal 10 bp Spread. Die beiden Stichproben belegen
keine eigene Ausführung. Alle Alternativen bleiben ohne Einfluss auf das Konto.

Funding wird nach dem Einstieg bis einschließlich Ausstieg gebucht. Fehler der optionalen Vergleichsrechnung erscheinen als shadow_error im Abschlussereignis, das Konto wird unabhängig davon fortgeschrieben.
