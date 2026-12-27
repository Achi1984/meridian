# ECO01–05 · Meridian · 27.12.2026

**LOCKED.** Betriebsprüfung zu [#3031](https://github.com/Achi1984/meridian/issues/3031#issuecomment-8129185542). Keine Strategieänderung, Aktivierung oder Order. M19.183 bleibt unverändert. Kein Zugriff auf 2027. Dezemberwerte dienen ausschließlich zur Prüfung der Buchungen und Zeitbelege. Der Stand ist fest, die Dateien enthalten weder Zeitplan noch Netzwerkclient. STATUS unverändert.

## ECO01 · Kosten

25 zentrale Konten mit 71 Abschlüssen und sieben offenen Positionen. 14 Journalabgleiche bei identischem Netto, Abschlusszahl und geschlossenen Positionen, elf direkt gemeldete Kosten. In Summe 87,23 USDT Gebühren bzw. Kosten und 2,80 USDT Fundingzufluss. Realisiert −655,81 USDT, mit offenen Positionen −567,35 USDT. Enthaltene Kosten nicht erneut abziehen. Gemeinsame Signale schließen eine Interpretation als diversifiziertes Portfolio aus. 40 ergänzende Vergleichszeilen, davon 21 mit separatem Kostenfeld und 18 mit Fundingfeld. Fehlende Angaben bleiben unbekannt.

| Modell | N | Brutto | Gebühren | Slippage separat | Fundingzufluss | Netto | Zusatzkosten bis null, bp je gehandeltem Nominal |
|---|---:|---:|---:|---:|---:|---:|---:|
| ALGO 60 | 6 | 5,5262 | 8,3712 | offen | −0,0046 | −2,8495 | bereits negativ |
| ALGO 120 | 5 | 18,8181 | 7,0132 | offen | −0,0046 | 11,8004 | 11,78 |
| ALGO 240 | 4 | 51,8506 | 5,6363 | offen | −0,0080 | 46,2063 | 57,39 |
| ALGO 480 | 3 | 38,1437 | 4,2267 | offen | −0,0126 | 33,9044 | 56,15 |
| WLD | 18 | 16,1619 | 2,8888 | 1,8055 | +0,0415 | 11,5090 | 31,87 |

USDT je 1.000 Startkapital. Zusatzkosten bis null = 10.000 × Netto / Summe der gehandelten Ein- und Ausstiegswerte. Reine Kostengrenze der erfassten Buchungen. Realisierte Gebühren des Brokers, Steuern, Arbeitszeit und Zusatzkosten sind damit nicht nachgewiesen. ALGO modelliert 7 bp je Seite auf den jeweiligen Handelswert. WLD rechnet mit 8 bp Gebühren und 5 bp Preisabschlag je Seite. Der zweite Rechenweg nutzt bereits angepasste Preise. Er zieht Slippage deshalb nicht nochmals ab. Beide Prüfungen übernehmen die Fundingbeträge aus dem Papierjournal.

## ECO02 und ECO03 · Zeit und Überschneidung

[37 Journaldateien](events.tsv) mit 35 zugehörigen [Befehlszeitpunkten](times.tsv). Mehrere Ereignisse im selben Job sind möglich. Vergleichsbuchungen zählen nicht. Die Logzeit ist der Zeitpunkt der protokollierten Python-Befehlszeile aus dem Simulationsjob. Ein Link je Beleg ist im privaten Bericht enthalten. Die Zeit belegt weder die erste Marktwahrnehmung noch einen ausführbaren Kurs. Alle 18 ALGO-Einstiege wurden erst später im jeweiligen Job verarbeitet. Für ALGO 240 beträgt die Spanne 24,45 bis 28,60 Minuten, Median 25,70 Minuten. Bei WLD lag die Signalerfassung in 18 von 18 Fällen später als der modellierte Einstieg, Median 14,04 Minuten. Ein Stop liegt im Einstiegsbalken. Keine Preisersetzung oder Simulation späterer Einstiege.

Exakte Eintrittszeiten für ALGO ergeben sechs unterschiedliche Zeitpunkte, davon drei in allen vier Varianten. Alle drei Eintritte von ALGO 480 sind in ALGO 240 enthalten. Paarvergleich über Schnittmenge geteilt durch Vereinigungsmenge. Keine Aussage zur Unabhängigkeit der sechs Zeitpunkte. Andere Märkte ohne vollständige Einzelzeitreihen bleiben offen.

## ECO04 und ECO05

[Methoden und Grenzen der synthetischen Kontrollen](STATS.md). Der Offline-Bericht zeigt Kosten, Zeitbelege, alle sechs ALGO-Paare und den jährlichen Mindestmehrertrag für drei Kapitalgrößen. Alle Eingaben bleiben lokal. Bei fehlendem Preisbeleg keine Freigabe. Für eine spätere separate Prüfung wären ein belegter Signalempfang, zeitgleiche handelbare Geld- und Briefkurse mit Tiefe, Menge sowie bestätigte Kosten erforderlich. Die bestehenden Bots liefern diese Nachweise nicht vollständig.

## Reproduktion

Python 3.11 oder neuer, Standardbibliothek. In diesem Ordner ausführen. Die ersten drei Befehle brauchen keine privaten Daten. Die übrigen setzen den unveränderten privaten Ordner input neben dem Quellordner voraus. Enthalten sind report.json aus v12-winners140, wld.json aus paper-dashboard-data/wld-breakout-forward.json, inventory.csv, costs.csv und die Ereignisdateien je Branch. Die Prüfsummen für JSON und CSV sind im Code gebunden. Die Journalprüfsummen folgen dem früheren Verfahren mit rstrip. Keine Rohdaten ins öffentliche Repository übernehmen.

```sh
sha256sum -c SHA256SUMS
python3 -B -m unittest -q
python3 -B stats_demo.py
python3 -B audit.py ../input
python3 -B independent.py ../input
python3 -B dashboard.py ../input > ECO.html
```

Zwei getrennte Codex-Rechenwege prüfen ALGO und WLD. Die übrigen Konten sind ein Abgleich der Berichts- und Kostenstände. Die frühere [Claude-Referenz](https://github.com/Achi1984/meridian/pull/2604) benutzt konstantes Gebührennominal. Ihre drei synthetischen Tests und die elf des [Copilot-Ledgers](https://github.com/Achi1984/meridian/blob/6ecd6b0c057bbfd9f7313a0bb8aab90089de834c/docs/copilot-review-183/ledger.py) liefen lokal. Sie sind keine Abnahme dieses Pakets. Neue externe Läufe wurden mangels belegter Kostenfreiheit nicht ausgelöst.
