# V12.61–66 · Zwei getrennte 120-Minuten-Konten

Ab 21.12.2026 09:00 UTC je 1.000 simulierte USDT auf v12-algo-120 und v12-icp-120. Je ein eigener Workflow, ohne Abhängigkeit von der Veröffentlichung des anderen. Nur main veröffentlicht, ohne Force-Push. STOP im jeweiligen Datenzweig hält neue Buchungen an. Globaler STOP vor der Berechnung, ein laufender Job kann zu Ende buchen. Nach Wiederaufnahme werden fehlende Kerzen nachgeholt. Keine automatische Wiederherstellung über 58 Tage Abruffenster.

Gleiches inverses Exhaustion-Signal wie V12.55. Eine Long-Position pro Konto, Nominalwert höchstens 1.000 USDT oder niedrigerer realisierter Kontostand. Keine Börsenaufträge, kein Hebel, kein initialer Stop. Einstieg zum Folge-Open und Ausgang acht Viertelstunden später, jeweils erst nach Bestätigung der Kerze. Je Seite 7 bp inklusive Schlupf, Funding nach Einstieg bis einschließlich Ausstieg. Revisionsprüfung für die letzten 97 Kerzen samt Funding. Frühere Revisionen sind außerhalb dieses Fensters nicht erkennbar.

Die [Studie](RESULTS.md) beeinflusst keines der Konten. Reproduktion mit python scripts/reversal120/study.py final.zip und python -m unittest discover -s scripts/reversal120.

## V12.66 · Status und Fortschritt

Die stündliche Kontrolle liest zweimal im Abstand von mindestens 35 Sekunden auf dem laufenden meridian-ai-scalper. Ausschließlich folgende Abfrage als unprivilegierter Leser. Keine Dateien oder Prozesse des Dienstes ändern.

```sh
cd /data/maker-v2-v5-20261220 && setpriv --reuid=10001 --regid=10001 --clear-groups python -IB -c 'import json,time;s=json.load(open("status.json"));c=json.load(open("checkpoint.json"));b=c["base"];print("V266",int(time.time()),s["start"],s["asof"],s["reported"],s["mode"],s["missing"],[(k,v["arm"],v["initial"],v["threshold"],(b["depth_test"] if k=="V2" else c[k])["last"]) for k,v in sorted(s["accounts"].items())])'
```

Die Ausgaben werden nach den Regeln in monitor.py ausgewertet. Zeit in UTC-Sekunden. Die vier last-Werte müssen jeweils mit asof übereinstimmen und zwischen den Abfragen steigen. Alter unter 180 Sekunden. Bei uneinheitlichem Stand einmal neu lesen, da die Dateien nacheinander ersetzt werden. Die Zahl missing ist kumulativ, neue Lücken und Stillstand getrennt melden. Zugriffsausfall ist ein eigener Alarm. Im Ersatzweg Dienstprotokolle auf Wiederanlauf und Fehler prüfen, fehlende Fehlermeldungen bescheinigen keinen Fortschritt. Der Dienstwächter watch.py bleibt unverändert.
