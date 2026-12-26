# M18 Referenzprüfung (Gegenprüfung zu #2544)

Eigenständige Python-Referenz, nur Standardbibliothek, keine Anbindung an Betrieb, Konten oder Daten.
Test: `python -m unittest discover -s scripts/m18_reference`

**Kein empirischer Nachweis.** Es wurden keine Rohdaten verwendet. Die Tests prüfen nur handgerechnete
Beispiele der Methodik. Die empirische Prüfung bleibt offen, bis Rohdaten (M13.44, Bybit-Journal) vorliegen.

## Festlegungen der Referenz (wo der Plan Spielraum lässt)
- Verfügbar ist, was bis D−1 00 UTC (inklusive) vorlag. Funding höchstens 8h alt, sonst fehlend.
- V = letzter Tag / Mittel der 20 Vortage je Coin, dann Median. R mit festem Korb (an beiden Tagen gültig).
- Strikte Ungleichungen (B>50 %, E>C, V>1). Null ist kein Vorzeichen, also keine Pause.
- Bootstrap: zirkuläre 4-Wochen-Blöcke über Kalenderwochen inklusive leerer Wochen,
  p = (1 + Treffer)/(gültige Ziehungen + 1), zweiseitig, Statistik um den beobachteten Wert zentriert.
- Holm: Familie 48, fehlende Tests als p=1. Robustheit: Kosten ×2, dann Wochen, dann Trades.

## Mögliche Verzerrungen
- Überlebensverzerrung, wenn ausgeschiedene Coins im Top-200-Universum fehlen.
- Look-ahead bei Rang/Universum, wenn nicht der damalige Stand verwendet wird.
- Überlappende Haltedauern (bis 120h) und gemeinsame Marktphasen: Trades nicht unabhängig, daher Wochenblöcke.
- Einmalige Stichprobe mit 48 Tests: Mehrfachtest-Risiko, nur Holm-korrigiert belastbar.
- Wenige Einstiegswochen: beste/schlechteste fünf Wochen sind nur Beschreibung.
- Bybit-Journal nicht mit Binance zusammenlegen (andere Funding-/Handelsbedingungen).

## Sperrgründe
- Liquidationen/Osiris ohne belegten Verfügbarkeitszeitpunkt: nur Lückenprotokoll.
- Datum (Europe/Vienna) vor jedem Datenzugriff prüfen, ab 2027 stoppen, keine Daten aus 2027.
- Keine Freigabe, keine Strategie- oder Kontoänderung aus diesem Ergebnis.
