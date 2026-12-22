# Meridian V12 · Maker-Reihe

Eigene Kennung M-LS, unabhängig von LS15–25 in #2166. Keine Orderanbindung.
Die Stichprobe ist dieselbe wie in #2164. 21. Oktober bis 1. Dezember 2026
UTC, 23 LS11-Signale, je 1.000 USDT, keine Auswahl nach Ergebnis.
[Orderbuch- und Trade-Archivlauf](https://github.com/Achi1984/meridian/actions/runs/50644037293).
Bei passiven Limits werden eindeutige Trade-IDs und das gesamte Kontraktvolumen der Kerze geprüft. Die manuelle Aktion Maker latency archive kann alle 138 Beobachtungen
reproduzieren. Jede Zeile enthält den letzten Buchstand bei Ankunft und
gegebenenfalls den ersten späteren aggressiven Gegenhandel jenseits des
Limits. Weder Warteschlange noch Teilfüllungen sind damit nachgewiesen.

* M-LS15 vergleicht 100, 250, 500, 1000, 2000 und 5000 ms ab Signalschluss.
  Kein Vorgriff auf spätere Updates. Verfall am Ende derselben Viertelstunde.
  Abweichende Haltedauern können spätere Signale blockieren. Der Stop gilt
  vorsichtshalber für die ganze Einstiegskerze, das Ziel erst danach.
* M-LS16 prüft bei 1000 ms, ob die ersten fünf Stufen der eigenen Seite
  mindestens 55 % der Kontrakte beider Seiten stellen. Long nutzt Gebote,
  Short Angebote. Keine Anpassung des Schwellenwerts nach Ergebnis.
* M-LS17 ersetzt bei 1000 ms das 2R-Ziel durch einen nachlaufenden Stop.
  R ist die ursprüngliche Stopdistanz. Ab einem Schlussgewinn von 1R folgt
  der Stop im Abstand 1R ab der nächsten Kerze und wird nie zurückgesetzt.
* M-LS18 beobachtet alle acht Varianten ab 21.12.2026 00:00 UTC getrennt.
  Ein Tag Vorlauf dient nur den Signalen. Archivabgleich täglich ab
  06:43 UTC mit einem zusätzlichen Tag Wartezeit. Maximal ein vollständiger
  UTC-Tag pro Lauf. Die erste Auswertung ist am 23.12. möglich. Bei Lücken
  bleibt der letzte Stand erhalten. Änderungen an der Simulation sperren
  die Fortsetzung der bisherigen Reihe. STOP hier oder in scripts/v12 pausiert.

Je Variante mit Standardkosten und doppelten Kosten. Maker 2 bp, Taker 5 bp,
Ausstiegsschlupf 2 bp, historisches Funding unverändert. Kontostand inklusive
offener Bewertung, Kennzahlen ohne besten Trade nur für geschlossene Trades.
Keine automatische Freigabe. Datenzweig v12-maker-data, Ordner maker-output.
report.json enthält Kennzahlen, development.json und forward.json enthalten
Einzelentscheidungen und Trades. Die Historie des Zweigs protokolliert die Läufe.

Die Kennungen x1 und x2 bezeichnen die beiden Kostenannahmen. Ein Tag
ohne Signal ist ein gültiger Beobachtungstag. Bei einem fehlenden Archiv
für einen passiven Einstieg pausiert der Vergleich aller Varianten bis
der betroffene Tag gemeinsam ausgewertet werden kann.
