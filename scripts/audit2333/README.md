# Unabhängige Prüfung der Stoppausführung #2333

Rein synthetisch, nur Standardbibliothek, keine Daten, keine Bots, keine Orders.
Aufruf: `python -m unittest discover -s scripts/audit2333`

## Methode (eigene Nachrechnung der Regeln aus #2333)
- Short, UTC-Einstieg zum Open der ersten Minute, 100 USDT Nominal, 120 h Haltedauer,
  lineare PnL, Kosten je Seite in bp auf das Nominal (inkl. Slippage).
- Stopp bei +10 % gegen den Short: erste Minute mit Hoch >= Einstieg*1,10.
  Prüfung ab der Einstiegsminute.
- Konservative Ausführung: max(Schwelle, Open der Triggerminute, Open der Folgeminute).
  Stress: max(konservativ, Hoch der Triggerminute). Ausstiegszeit = Folgeminute.
  Fehlt die Folgeminute, ist der Fall ungültig.
- Lücken in den Minuten (fehlende Minute) machen den Fall ungültig, nie still ausgelassen.
- Funding: Abrechnungen mit Einstieg < t <= Ausstieg. Eine Abrechnung exakt zum
  Einstiegszeitpunkt gehört nicht dazu (Position existiert noch nicht), eine exakt zum
  Ausstieg gehört dazu („bis einschließlich Ausstieg“). Short erhält bei Satz > 0.
  Bewertung mit dem Open der Minute der Abrechnung.
- Annahme: #2332 war nicht abrufbar; die Funding-Konvention oben ist eine Annahme und
  mit dem Produktivcode abzugleichen.
- Gleitkomma: Schwellenvergleich mit relativer Toleranz 1e-12, sonst löst ein Hoch exakt auf +10 % nicht aus (100*1,1 = 110,00000000000001).
