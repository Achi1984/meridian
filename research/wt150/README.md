# WT121–150 · Was von den ALGO- und SOL-Ergebnissen übrig bleibt

**Entscheidung für die Forschung.** Keine Übernahme als eigenständige Paperstrategie. Das bisherige ALGO-Limitmodell wird als Ausführungsnachweis verworfen. Die gemessenen Handelsdaten eignen sich weiter für Ausführungstests. SOL bleibt ein historischer Befund mit starker Konzentration im Jahr 2025. Keine Parameteränderung, keine Aktivierung und keine Änderung bestehender Konten.

[Methodik](METHOD.md) · [Vorabplan](PLAN.md) · [Ergebnisse](results.csv) · [90 ALGO-Signale](orders.csv) · [weitere Liquidationsdaten](extra.csv) · [OI-Zusatzprüfung](ticker.csv)

## ALGO · Die angenommene Sekunde verändert die Auswahl

Januar 2022 bis November 2026. Start je 150 USDT, historische Finanzierung und modellierte Ausführungskosten. Das passive Limit entspricht dem letzten abgeschlossenen 15-Minuten-Schluss. Gewinnziel und Stop sowie Größe bleiben wie in WT120. Die Ausführungsprüfung nutzt 510.660 Binance-Einzeltransaktionen aus den 90 Kandidatenbalken an 34 Tagen.

| Ausführung | Abschlüsse | Endstand | Max. Rückgang¹ | Doppelte Kosten | Ohne beste 3 Tage |
|---|---:|---:|---:|---:|---:|
| Aktiv ab Eröffnung | 72 | 159,04 | 7,50 % | 148,69 | 146,70 |
| Bisheriges Limit | 22 | 167,56 | 2,66 % | 165,36 | 156,36 |
| Limit ab einer Sekunde | 24 | 159,73 | 4,20 % | 157,43 | 147,53 |

¹ Rückgang zwischen abgeschlossenen Positionen. Die Reihen belegen unterschiedliche Zeiten. Die angenommene Sekunde ist ein vorab festgelegtes Szenario, keine gemessene Netzwerklatenz.

Die Prüfung ab Millisekunde null reproduziert alle 90 bisherigen Ja/Nein-Entscheidungen. Vor der Belegung sind 23 Füllungen möglich. Mit der Sekunde fallen sechs weg und zehn kommen hinzu. Von den nun 27 möglichen Füllungen werden 24 an zwölf Einstiegstagen abgerechnet. 89 zeitnahe Geld- und Briefkurse lagen vor. Bei allen 27 möglichen Füllungen war das Limit laut beobachtetem Quote auf der passiven Seite. Eine tatsächlich ausgeführte eigene Order ist damit nicht bewiesen.

**Direkter Vergleich.** Auf 71 identischen Versuchen endete der aktive Einstieg bei 160,80 und der verzögerte passive bei 153,93. Auf den 20 gefüllten Versuchen allein erreichte die aktive Seite 152,92. Das Limit half dort um rund 1,01 USDT. Bei den 51 ungefüllten Versuchen entfielen 23 Gewinner und 28 Verlierer. Diese ausgelassenen aktiven Abschlüsse hätten isoliert 157,73 ergeben. Die belegte Zeit beträgt in diesem Paarvergleich 414,5 gegenüber 102,5 Stunden auf dem Viertelstundenraster.

## SOL · Die Mehrheit des Gewinns hängt an 2025

234 Abschlüsse mit 104 Gewinnen und 1.421 belegten Rasterstunden. Endstand 182,13 USDT, bei doppelten Kosten 146,40 und ohne die drei besten Einstiegstage 162,80. Der größte Rückgang beträgt 11,08 % zwischen Abschlüssen.

| Weggelassenes Einstiegsjahr | Endstand | Doppelte Kosten |
|---|---:|---:|
| 2022 | 173,43 | 146,89 |
| 2023 | 192,47 | 160,48 |
| 2024 | 181,14 | 153,99 |
| 2025 | 151,01 | 126,09 |
| 2026 bis November | 180,75 | 140,90 |

Die 93 Trades bei positivem BTC-Verlauf über 24 Stunden enden isoliert bei 173,88 und bei doppelten Kosten bei 159,43. Die 141 bei negativem Verlauf enden bei 157,11 bzw. 137,74. Diese Aufteilung beschreibt bereits ausgeführte Trades. Ein eigener BTC-Filter wurde weder optimiert noch freigegeben.

## Daten und Grenzen

Die Signale beruhen auf den verfügbaren Monatsersten. Die 59 SOL- und 58 ALGO-Stichtage bilden keine durchgehende Liquidationshistorie. Die ALGO-Datei vom 1. August 2024 bleibt wie in WT120 wegen eines ungültigen Werts ausgesondert.

Die separate Abdeckungsprüfung erschließt 7.557 zusätzliche direkte Meldungen und 410 Kaskaden an 26 Coin-Tagen. Im Dezember 2021 und Dezember 2026 sind 75 Fälle über die bisherigen OI-Metriken auswertbar, davon 24 mit beiden Bedingungen. Für Januar bis November 2021 sind 327 von 335 weiteren Fällen über zeitnahe Tardis-Derivate-Ticker prüfbar, davon 110 mit beiden Bedingungen. Acht Fälle bleiben offen. Die Datenquellen für OI unterscheiden sich. Die Zusatzstichproben belegen die Verfügbarkeit, keine neue Rendite.

[Hauptlauf](https://github.com/Achi1984/meridian/actions/runs/53198672323) · [Zusatzprüfung](https://github.com/Achi1984/meridian/actions/runs/53198934187) · [Binance-Datenbeschreibung](https://github.com/binance/binance-public-data) · [Entfernung der USD-M-Liquidationsarchive](https://github.com/binance/binance-public-data/issues/337) · [Tardis-Datenabdeckung](https://docs.tardis.dev/historical-data-details/binance-futures)

## Gegenprüfung

[Claude #3772](https://github.com/Achi1984/meridian/blob/c732e89b0dbd6ee9891c3ae3948a64b3249905f0/research/wt150-claude/tape_ref.py) bestätigt die modellierte erste Ausführung auf den reduzierten Zeitfolgen aller 90 Kandidaten und 15.552 Grenzfällen. [Copilot #3774](https://github.com/Achi1984/meridian/blob/631a0be4383486f1ee90930a5e1b06c3bc1e0dc8/research/wt150-copilot/occupancy_ref.py) bestätigt die Belegungsdauer aller sechs Reihen. Zwölf lokale Tests sind bestanden. Die exportierten Dateien ledger.json und quotes.json stimmen per SHA-256 mit den beiden GitHub-Läufen überein. Diese Prüfungen betreffen die Umsetzung der Modellregeln.
