# V12.43–48 · Richtungs- und Zeitvergleich

Versuchsplan #2189. Lokale Umgebung PYTHONPATH=scripts/forward_lab:scripts/night_lab:scripts/alt_lab:scripts/v12.
Mit python3 scripts/forward_lab/pairs.py final.zip die 46 archivierten
Märkte aus dem unveränderten Actions-Artefakt 17409008188 (Run 50732623169)
auswerten. Die SHA-256-Prüfung verlangt exakt das Original. study.json
enthält Summen, historic-trades.jsonl.gz alle Positionen. 42 und 18 Tage
sind historische Diagnosefenster. Sie sind keine neuen Vorwärtsdaten.

* 43/45 – Jede Entscheidung aus night.factory wird je Idee mindestens
  vier Kerzen von der nächsten getrennt. Original und Gegenseite starten
  sofort oder nach einer bzw. zwei Viertelstunden. Nur vollständige
  Sechsergruppen. Gleicher Nominalwert 1.000 USDT, eine Stunde Haltedauer
  ab Einstieg. Durch die Verzögerung verschiebt sich auch der Ausstieg.
  Keine Kapitalsumme über Coins. Kosten 7 bp je Seite, im Stress 14 bp.
  Funding vor Ausstieg und vor Neueinstieg am jeweiligen Open.
* 44/48 – MFE und MAE sind Bruttoausschläge innerhalb der vier Kerzen.
  interim ist das beste simulierte Netto nach 15, 30 oder 45 Minuten.
  Verlustdiagnose in Reihenfolge: gave_back = positiver Zwischenstand,
  costs = nach Funding vor Ausführungskosten mindestens null,
  intrabar_only = günstiger Bruttoausschlag ohne positives Zwischen-Open,
  adverse = kein günstiger Ausschlag. Keine kausale Attribution.
  exit_test nimmt nach 0,5 % günstigem Schluss am nächsten Open alles mit.
  Dieser Zusatz wird über Gewinner und Verlierer gerechnet. Er ist rein
  explorativ und ändert keinen der sechs vorab festgelegten Ausstiege.
* 46 – depth.py prüft das erste historische späte Lead-Lag-Signal von
  ETH und SOL in beiden Richtungen. Durchhandeln ist keine Fill-Bestätigung.
* 47 – UTC-Lauf 21.12.2026 06:15 bis 20.01.2027 06:15 exklusiv. Historie
  davor nur Indikatorvorlauf. Alle Läufe berechnen den vollständigen
  Zeitraum bis zur letzten bestätigten Kerze kumulativ neu. Spätere
  Datenrevisionen sind durch Vergleich der Artefakte erkennbar. Nicht
  addieren. Änderungen der festgeschriebenen Quellen stoppen den Lauf.
  Fehlende Daten blockieren die Gesamtwertung. Kein Livehandel, keine
  Botzugriffe. Der STOP-Check gilt beim Start. Der erste Lauf vor dem
  ersten vollständigen Sechserpaket ist nur ein technischer Starttest.

Eine vollständige Gruppe benötigt nach der Entscheidung sieben bestätigte
Kerzen einschließlich der Kerze des letzten Exit-Open. Spätere Änderungen
der Börsendaten können die neu berechneten Zahlen verändern. Die Regeldatei
erfasst auch mittelbare Importe des Marktlesers. Die Kontrolle rechnet die
Zwischenwerte und den zusätzlichen Ausstieg separat nach.
