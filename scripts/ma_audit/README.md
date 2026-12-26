# MA01 / MA06 · Prüfung der veröffentlichten M15.94-Journale

Auftrag #2524, Plan #2520, Datengrundlage #2521 im Stand 7023921a4938f1495f467d9afefe7dea2a2a074f.
Nur historische CSV-Dateien aus scripts/m1594, per SHA-256 fixiert. Kein Netz, kein Agentenstart.
Im Ordner scripts/ma_audit mit Python 3.11+ und NumPy 2.3.5 ausführen.

    python -m unittest -v
    python audit.py > /tmp/ma1594.csv && diff -u trials.csv /tmp/ma1594.csv

Das Register enthält alle 16 publizierten Fälle dieser Familie. Ein Haupttest,
15 Diagnosen, keine 16 unabhängigen Versuche. Kein globaler Versuchszähler,
keine DSR-Schätzung oder Freigabe. Nicht publizierte Versuche bleiben unbekannt.

## Abgleich

308 Ereignisse, davon 108 am Volumenfilter und vier an fehlenden Preisen gescheitert.
196 Signale ergeben in beiden Konten je 195 Buchungen. Am 30.06.2024 waren beim
Tag-30-Short auf 1000BEERUSDT SPEC, XCH, NYAN und OSMO noch offen. Das Viererlimit
erklärt die Auslassung. Geprüft werden Signalidentität, Reihenfolge nach Umsatz,
Belegung aus publizierten Ausstiegsstunden, Größe und Buchungsidentität.
Keine Rekonstruktion des freien Kapitals, der Kurse oder der Ausführungen aus Rohdaten.

- summary_except_dd (12 Fälle) prüft Anzahl, Summe, Mittelwert, Streuung, Trefferquote,
  Netto ohne die besten aufgerundeten 5 % und die Intervallgrenzen gegen die Journale.
  Rundung berücksichtigt sechs Stellen im Journal und vier in results.csv.
  Pro Tag- und Jahresgruppe ist der Abgleich eine rechnerische Teilmengenprüfung.
- inventory_only (4 Fälle) übernimmt ausschließlich publizierte Werte. Doppelte Kosten
  beider Regeln und Stopps mit 50 bp brauchen neue Kurswege bzw. erneute Simulation.
  Der Umsatzfilter ergibt beim bloßen Filtern 172 statt 173 Buchungen, weil sich
  die Platzbelegung ändern kann.
- dd ist überall übernommen und vor Funding berechnet. Für die Stundenkurve fehlen
  Zwischenbewertungen. Die Fundingabzüge von 1,02/2,39 USDT sind Annahmen.
- Vierwochenblöcke, Seed 1594, 5000 Ziehungen. empty_draws zählt Ziehungen ohne
  Trades, die das Original als null bewertet. Nur Tag 30 Long ist betroffen
  (12 bei sieben Trades). Leer bedeutet ungeprüft oder kein Intervall (<8 Wochen).
  Der Haupttest hat keine Leerziehungen. Die Untergrenze bleibt negativ.

M15.71 erreicht netto +425,61 USDT, ohne die zehn größten Gewinne −186,55 USDT.
M15.70 erreicht +311,81 bzw. −647,09 USDT. Beide Konten verwenden dieselben Signale.
Keine Übertragung auf laufende Paper- oder Demo-Konten.
