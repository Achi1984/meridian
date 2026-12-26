# M17.10 · Offline-Abnahme zu #2536

Stand 26.12.2026. Nur der eingefrorene CSV-Stand von #2532 auf Basis von
#2534 (`70431e0c9dc2d442a33d11421023dfa6403e46aa`) ist zulässig.

```sh
python -B -m unittest discover -s scripts/m17/acceptance_2536
python -B scripts/m17/acceptance_2536/audit.py
```

Acht Tests lokal bestanden. Beide Märkte enthalten jeweils genau fünf Regeln.
Der Prüfer rekonstruiert die Definitions-IDs und die ursprünglichen Prüfkriterien
aus den publizierten Aggregaten. Neun Regeln sind bereits dort verworfen.
Für den nachträglichen kombinierten Stress wird die veröffentlichte Summe
bei doppelten Kosten ohne die fünf besten Stress-Trades durch n minus fünf
geteilt. Alle zehn Werte sind negativ. ETH surge erreicht −0,1164 % je
verbliebenem Trade (114 von 119). Die Ausgabe enthält alle Einzelentscheidungen.

Exit 0 bestätigt allein die Integrität der Prüfung. Sämtliche Regeln bleiben
gesperrt. Ungültige Evidenz oder die Wiener Datumssperre stoppen den Lauf
vor der Ergebnisausgabe. Keine Neuberechnung aus Trade-Rohdaten, kein neuer
Testzeitraum, kein unabhängiges Review und keine Ausführungsfreigabe.
Die Sperrgründe beziehen sich auf den eingefrorenen Stand.
