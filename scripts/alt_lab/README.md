# V12.36–42 · Altcoin-Archivstudie

Grundgesamtheit für die Rückschau ist die Top 100 aus paper-dashboard-data,
spot-discovery.json vom 21.12.2026 04:57:00 UTC, erste Seite 04:56:16 UTC
mit Kennzeichnung stale. ranks.json enthält Rang, CoinGecko-ID, Symbol,
Spotbörse, Paar und Identitätsquelle. 46 Kandidaten, 7 Referenz- oder
gedeckte Werte, 47 ohne passende OKX-Zuordnung. Kein historisches
Indexuniversum. Ausfälle werden in results.json je Coin protokolliert.
Ein vorhandenes Spotpaar allein reicht nicht aus. Dazu müssen ein aktiver
linearer USDT-Swap, vollständige 15m-Kerzen und eine lückenlose
Funding-Zeitreihe vorliegen. Heutige Tickgröße als Näherung.
Der aktuelle STOP auf main und v12-data wird zu Jobbeginn unabhängig
vom festen BTC-Archiv geprüft. Ein bereits gestarteter Lauf wird dadurch
nicht unterbrochen. Nur lesende Forschung, kein automatisches Deployment.

* 36 – Taker zum Open (7 bp pro Seite) gegen Maker zum passiv gerundeten
  letzten Schluss (2 bp beim Einstieg, 7 bp beim Ausstieg). Nur bei strikt
  passendem Open und Durchhandeln in derselben Kerze. Warteschlange und
  Teilfüllungen unbekannt. Die Orderbuchprobe verwendet separat den ersten
  späten ETH/SOL-Short und 100/1000/2000 ms Verzögerung.
* 37/38 – Fix vier Kerzen, dynamisch nach zwei bis acht Kerzen bei
  Gegenbewegung über zwei Kerzen, gestuft nach 0,5 % günstigem Schluss
  die Hälfte am nächsten Open und 0,5 % nachgezogener Stop für den Rest.
  Keine initiale Absicherung. Volle maximale Dauer vor Fensterende nötig.
* 39/40 – Jede Idee aus night.factory einschließlich Exhaustion Short läuft
  ohne und mit BTC-24h-Richtung, Mindestvolumen am Median und passendem
  Kerzenkörper. Letzterer ist nur ein Richtungsmerkmal. Die separate
  alt-flow-Studie misst tatsächliches aggressives Handelsvolumen.
* 41/42 – Nur die ersten 42 Tage wählen pro Idee und Coin maximal einmal
  20 % eines virtuellen 1.000-USDT-Budgets. Die letzten 18 Tage messen
  die unveränderten Gewichte. Alle Varianten bleiben für Handel gesperrt.
  Der realisierte Drawdown unterschätzt mögliche offene Verluste.
  Mehrfachtests und bereits betrachtete Zeitfenster verhindern belastbare
  Aussagen zur zukünftigen Rendite.

Jeder Trade nutzt 1.000 USDT nominal. Funding vor Ausstieg und Einstieg.
Stress verdoppelt Gebühren und Schlupf, Funding bleibt signiert.
Die 36 Reihen pro Markt sind Alternativen, ihre Summen kein Kontoverlauf.
Die Kontrolle muss exakt V12.31 entsprechen. Altcoin- und Trade-Archive
werden bei jedem manuellen Lauf neu angefordert. Für denselben Datenstand
das jeweilige Actions-Artefakt verwenden.
