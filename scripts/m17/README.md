# M17.01–05 · Auswahl und Risikomodell im Offline-Test

[Vorabplan #2529](https://github.com/Achi1984/meridian/issues/2529) auf #2528.
Keine Freigabe. Die Liste der Gewinner ist leer. Keine bestehenden Strategien,
Agenten, Konten oder Zeitpläne werden beeinflusst. Kein Netzwerkzugriff.
Aus scripts/m17, Python 3.11 oder neuer, nur Standardbibliothek.

    python -m unittest -v
    python study.py > /tmp/m17.json && diff -u rehearsal.json /tmp/m17.json
    python mood.py /pfad/zu/stunden.csv > /tmp/phasen.csv

## Auswahl und Rangfolge

selection.screen nimmt Tripel aus Versionskennung, Fenstern und Nachweisen
wie in test_selection.py entgegen. Die policy_version bezeichnet die vorab
fixierte Auswahlregel. selected bezeichnet die je Trainingsfenster gewählte
Variante. Für jedes Halbjahr sind positive Nettorendite, Mehrertrag und
kleinerer maximaler Rückgang als beim gleichen Vergleich erforderlich.
Unter den bestandenen Regeln entscheidet der kleinste Mehrertrag über alle
Fenster, dann der geringste maximale Rückgang, dann die Kennung.
Kein Vergleich verschiedener Märkte oder Zeiträume in einer Rangfolge.

Zusätzlich erforderlich sind t > 3, Holm < 0,05, Deflated Sharpe > 0,95,
positiver Stresstest und positives Netto ohne Spitzengewinne. Externe
Prüfungen müssen den vorab bestimmten Umfang, unberührte Daten, Kosten,
unabhängige Kontrolle und versionsgleiche Paper-Ausführungen bestätigen.
Das Modul prüft die übergebenen Werte und Kennungen. Es authentifiziert
keine Nachweise und erfindet keine fehlenden Statistiken. Keinesfalls
die 1.952 MA-Registerzeilen als Zahl unabhängiger Versuche einsetzen.
Die Grenzwerte sind Auswahlregeln für diese Untersuchung, keine Garantien.

## Historische Diagnose

Die acht Archivzeilen in rehearsal.json stammen aus M15.91 (crypto_only)
und M15.94. Sie sind übernommene Teilergebnisse in USDT. Es fehlen insbesondere
vergleichbare Testfenster mit Benchmark. Im separaten held_back-Ausschnitt
liegen M15.70 bei −346,03 und M15.71 sowie M15.73 bei je −305,71 USDT
im Stress. Im Bybit-Test fehlt nach Entfernen der besten 5 % der Trades
bei beiden geprüften Regeln ein positiver Rest. Kein Zusammenzählen.

## Walk-forward und technischer Probelauf

walk.py verlangt lückenlose Tagesreihen mit expliziten Gebühren, Slippage
und Funding. 24 Monate Auswahl nach Netto, dann sechs Monate Prüfung.
Training darf abgeschlossene frühere Fenster nutzen. Kein Optimieren
anhand des unmittelbar folgenden Fensters. Tägliche Marktbewertung,
Rückgang vom bisherigen Höchststand jedes Fensters, keine Intraday-Aussage.
Zeitstempel allein beweisen keine korrekte Signalerzeugung.

study.py fixiert drei Eingaben per SHA-256. Aus archivierten 4h-Kursen
werden UTC-Tagesopens entnommen. Long bei steigendem Open über fünf
oder zehn Tage bis einschließlich Vortag, sonst Cash. Fehlende Anlaufhistorie
bedeutet Cash. Test des Spot-Modells ohne Hebel, Funding null, pro Seite
7 bp Gebühren und 3 bp Slippage als Annahme. Kosten bezogen auf
gehandeltes Nominal, modelliert als Abzug von der Tagesrendite. Positionen
werden zum Halbjahresende glattgestellt, auch beim Vergleich. Gesondert
uninterrupted_hold mit einmaligem Kauf und Verkauf zur Einordnung.
Kein Nachweis einer handelbaren Spot-Ausführung. Trainingsbeginn 01.01.2020.
Auswertung 01.01.2022 bis 30.06.2026 einschließlich, neun Fenster.

| Markt | Rollierende Auswahl | Halten mit Halbjahreswechsel | Durchgehend halten | Positiv, besser und weniger Rückgang |
|---|---:|---:|---:|---:|
| BTC | −14,67 % | +24,55 % | +26,58 % | 0/9 |
| ETH | −19,18 % | −58,04 % | −57,42 % | 2/9 |

Bekannte Daten, technischer Test, keine unabhängige Bestätigung.
Alle Fenster stehen mit gewählter Variante in rehearsal.json.

## Marktphasen und Risiko

mood.py benötigt echte stündliche UTC-Schlusskurse mit den Spalten time,close.
24 Stunden Vorlauf, zweimalige Bestätigung, Schwellen siehe Modul. Nur
synthetisch geprüft. Das 4h-Archiv liefert keine stündlichen Beobachtungen.
Keine automatische Umschaltung. Stressmeldungen sind keine Orderanweisung.

selection.paper_gate übergibt nur akzeptierte Versionen an risk.Gate.
Ein gemeinsamer Zustand pro simuliertem Konto, ein schreibender Prozess.
Modellgrenzen: 0,5 % Stopprisiko inklusive Kosten je Korrelationsgruppe,
1,5 % insgesamt, drei Plätze, maximal einfaches Nominal, Halt bei 3 %
Tagesverlust, 15 % Rückgang, Preisen ab 60 Sekunden Alter oder KILL.
Gruppen, Preisversorgung, Positionsschutz, Kontowerte, Zustandsablage und
Wiederanlauf sind Aufgaben eines künftigen Adapters. Nur vertrauenswürdige
Snapshots. Ein Halt sperrt neue Reservierungen. Er führt keine Glattstellung
aus. Die Fehlerproben decken das lokale Modell ab, keinen Brokerbetrieb.
