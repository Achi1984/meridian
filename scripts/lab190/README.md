# V12.186–190 · Historische Gegenproben (#2243)

Ausgangspunkt ist [V12.182](../lab185/README.md). Je Panel 1.000 USDT,
je Markt 25 % seines gleichen Startanteils, ohne Wiederanlage. Bruttobeträge
und Kosten in den Einzelzeilen mit monetary_scale multiplizieren. Stress
verdoppelt Gebühren und Slippage. Ohne drei entfernt separat die drei
größten positiven Nettoergebnisse. Keine Konten, keine laufenden Aufträge.

- 186 vergleicht Taker auf den V182-Signalen, getrennt nach späterem
  Maker-Ergebnis. Diese Gruppierung ist keine handelbare Vorhersage.
  Gleichstand am Open wird wegen unbekannter Geld-/Briefseite abgelehnt.
- 187 nutzt 27.11.–20.12.2026 nach V178. OKX-Preise und Funding, Binance-
  Signale. Aktuelle Liquidität und vollständige Historie verzerren die
  Auswahl. 20 Märkte, je 12,50 USDT pro Trade. Keine Latenzreihe hier.
- 188 verschiebt die Limitaufgabe um 1 bzw. 5 Minuten, bei gleichem Limit
  und unverändertem Ablauf. Die Minutenkerzen müssen zum 15m-Balken passen.
  Das ist ein Verzögerungstest, keine Messung der Börsenlatenz. Durchhandel
  modelliert volle Ausführung ohne Warteschlange und Teilfüllungen.
- 189 gruppiert nach Coin und bereits bekannter 24h-Kursänderung
  (ab +2 %, bis −2 %, sonst seitwärts), jeweils auf Basis des Maker-Modells.
- 190 startet zwei getrennte Jahresblöcke auf Binance für BTC, ETH und SOL
  am 01.12.2024 und 01.12.2025 UTC. Keine Übernahme über die Grenze.
  Das jüngere Jahr war Entwicklungsgrundlage. Das ältere ist eine historische
  Gegenprobe, kein unabhängiger Vorwärtstest. Fehlende Flow-Daten sperren
  Einstiege. Ergebnisse und Quelldaten-Nachweise im jeweiligen JSON-Artefakt.
