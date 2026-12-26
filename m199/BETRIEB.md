# ALGO · Betriebsstand

26.12.2026 20:21 Uhr Wien. Isolierter Start in der geprüften Arbeitsumgebung mit je 1.000 simulierten USDT. [Konto-Schnappschuss](ALGO.md) mit Stand im Dokument. Kein automatischer GitHub-Abgleich. Der lokale Beobachter läuft nur bei verfügbarer Sitzung. Nach Ende der Sitzung ist kein Dauerbetrieb belegt. Keine Garantie für lückenlose Erfassung. Kein Ersatz durch andere Börsen.

Die Sicherheitsprüfungen in #2649 und #2650 sind grün. Der unabhängige GitHub-Laufzeittest [51995658973](https://github.com/Achi1984/meridian/actions/runs/51995658973) scheiterte am Binance-Spotzugriff mit HTTP 451. Dort läuft kein Bot. Die Aufgabenplanung konnte keinen zusätzlichen Zeitplan einrichten. Bestehende Aufgaben unverändert. Konten vor einem späteren Umzug mit dem letzten lokalen Stand abgleichen, niemals neu initialisieren. Keine Daten ab 2027.

Revision [3a12291](https://github.com/Achi1984/meridian/tree/3a1229163fd76416b70fecc9a60245f79aca1fae/scripts/m199). Der lokale Beobachter ruft dieselbe Beobachtungsfunktion nach jedem Viertelstundenschluss auf. Vor einem Wechsel anhalten, um doppelte Fortschreibung auszuschließen.