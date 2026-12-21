# Meridian V12.26–29

Reine Auswertung der BTC-USDT-SWAP-Archive. [Erste Stichprobe](snapshot.md)
mit v12-data c30daa3cb7b3b3a6c7d87cd3cd7a9b986ac30266 und v12-maker-data 09eaa1c7c791b048d4a68a59459641b4f729b5fc.
Lokal python3 scripts/phase_lab/study.py rolling/output maker/maker-output fixed/output
mit den drei ausgecheckten Archiven. fixed entspricht dem oben genannten v12-data-Stand.
Der tägliche Bericht nutzt für Maker die feste Historie und für die übrigen
Reihen die jeweils jüngsten archivierten 60 Tage. Datenende beachten.
Wiederholte Fenster überlappen sich. Keine unabhängigen Vorwärtstage addieren.

* 26 – 15-Minuten-Takt. Nur Daten bis zum Signalschluss. Crash bei −3 % in einer Stunde
  oder −8 % am Tag sofort. Sonstige Wechsel nach zwei gleichen Messungen.
  Erholung ab 3 % über Tagestief der Schlusskurse bei positiver Stunde und negativem Tag.
  Volatil ab 0,6 % Standardabweichung der letzten 96 Viertelstundenrenditen.
  Sonst Tagesrendite ab +3 % stark aufwärts, ab +1 % aufwärts, bis −1 % abwärts,
  dazwischen seitwärts. Long in Aufwärtsphasen, Erholung und Seitwärtsmarkt,
  Short in Abwärtsphase, Crash und Seitwärtsmarkt. Volatil sperrt beide.
* 27 – phases.json enthält Zeitreihe, Einzelergebnisse und Nettosummen je
  Variante und Phase. Nur geschlossene Trades mit bestehenden Kosten und Größen.
  Unbekannte Phasen separat. Kein neuer Einstieg bei frei gewordenem Platz,
  keine Neuskalierung, kein simuliertes Kontoguthaben. Stress separat aus
  den jeweiligen Kostenläufen, deren Trades abweichen können.
* 28 – Rangfolge nach Netto innerhalb jeder Familie. Sperrgründe je Variante.
  100 Trades, PF ab 1,3, beide Kostenläufe positiv auch ohne besten Trade,
  beide besser als passende Kontrolle. Für die Archivdaten fehlen bestätigte
  30 Vorwärtstage, marktbewerteter Drawdown unter 10 %, korrigierter p-Wert
  unter 0,05 und unabhängige Freigabe. Kein automatischer Gewinner.
  Holdout bezeichnet die Herkunft. Diese explorative Sicht ist kein neuer Blindtest.
* 29 – Volumen mindestens halber Median der vorherigen 96 Kerzen,
  Amihud höchstens doppelter Median desselben Fensters. Umsatz geschätzt aus
  Kontrakten × 0,01 BTC × Schlusskurs. Kein Ersatz für echte Orderbuchtiefe.
  Nullmedian der Illiquidität sperrt. Die Grenzen sind Testannahmen.
