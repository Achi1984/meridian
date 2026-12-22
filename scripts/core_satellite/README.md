# Kern und dynamischer Anteil

[Festlegung](https://github.com/Achi1984/meridian/issues/2269#issuecomment-7963057949) · [Ergebnisse](results.csv) · [Ausführungen](allocations.csv) · [Nachträgliche Normierung](supplement.csv)

Keine Variante besteht. 2019–2021 blieben beide nach Kosten hinter den drei Hauptkontrollen. 2022–2025 gewann Gold gegenüber dem monatlichen Ausgleich 143,02 USD je 10.000 USD bei geringerem maximalem Rückgang. Die angestrebte passive Einmalanlage mit gleichem mittlerem Kapitaleinsatz hätte aber 11.152,93 USD benötigt. Das zweite Fenster kann die Hürde daher ebenfalls nicht erfüllen.

## Was wird verglichen?

- Je Fenster 10.000 USD. Hold kauft einmal BTC, ETH und QQQ zu gleichen Teilen. Monthly stellt die Drittel monatlich wieder her. Cash und Gold zielen monatlich auf je 20 % Kern in diesen drei Titeln plus je ein Drittel des 40-%-Anteils mal Stufe. Der frei werdende Anteil bleibt in USD oder geht in GLD. Kern und Satellit sind Zielgewichte im selben Depot. Die 60 % sind keine garantierte Untergrenze.
- Stufe 100/75/50/25 % je Titel auf Basis von zwei nicht überlappenden Schlüssen oberhalb 102 % oder unterhalb 98 % des gleitenden 200-Sitzungs-Mittels. Ein Schritt pro Paar, verfügbar ab Open t+2, ausgewertet am ersten gemeinsamen Handelstag des Monats. Frühere Daten dienen dem Vorlauf.
- Zielbeträge basieren auf dem letzten Schlussvermögen plus Zins nach Abzug einer Kaufreserve. BTC und ETH am UTC-Open vor QQQ und GLD am US-Open. Kein Kredit und kein Nachkauf nach der zweiten Gruppe. Verkaufserlöse aus ETFs stehen beim Kryptokauf noch nicht zur Verfügung. 2022–2025 musste Gold bei Basiskosten in 25 von 48 Monaten die Krypto-Käufe kürzen, Cash in 10. Daher vergleicht der Test auch die Ausführbarkeit. Im Journal stehen erreichte Dollarbeträge zu den jeweiligen Eröffnungen. Unfilled ist nicht ausgeführtes Kaufvolumen, kein Verlust.
- Passive skaliert den einmal gekauften Drittelkorb auf den zeitlichen Mittelwert der investierten Schlusswerte einschließlich GLD, ohne USD. Assets gleicht jeden Titel separat ab. Beide sind rückblickende Kontrollen. Required enthält dafür die benötigten Kaufbeträge inkl. Kosten, sonst das Startbudget. Fehlende Ergebnisse erfordern Kredit.
- [Zusatzdiagnose](https://github.com/Achi1984/meridian/issues/2269#issuecomment-7963088277) nur bei fehlendem passivem Vergleich. Das Verhältnis der durchschnittlichen investierten Dollarbeträge von Halten zu dynamisch skaliert den dynamischen Tagesverlauf. Der Rest liegt ab Start separat verzinst. So ist das eingesetzte Kapital gleich, die Risikostruktur kann abweichen. Das nachträgliche Ergebnis zählt nicht für die Hürde.

## Daten und Reproduktion

Wie [#2268](https://github.com/Achi1984/meridian/pull/2268) adjustierte Yahoo-Tageskurse, BTC und ETH Spot, Nasdaq-100 über QQQ, Gold über GLD. Bekannte historische Daten. Täglicher Drawdown ab Start inkl. Verkaufsreserve, geschlossene ETF-Tage fortgeschrieben. Je Seite in Basispunkten Gebühr, halber Spread und Slippage 10/5/10 für Krypto und 2/4/4 für ETFs. Einschließlich Erstkauf und Schlussverkauf. USD-Zins täglich ab Tag zwei auf Vortagescash mit ACT/365, [FEDFUNDS](https://fred.stlouisfed.org/series/FEDFUNDS) zwei Monate verzögert minus 0,50 Prozentpunkte, mindestens null. Stress verdoppelt Kosten und Zinsabschlag. Kein Funding, keine persönlichen Steuern, FX oder Verwahrung.

Mit Python 3.12 im Studienordner und original.zip aus [Lauf 51116137425](https://github.com/Achi1984/meridian/actions/runs/51116137425), Artefakt 17572037400 mit begrenzter Verfügbarkeit, zuerst python -m unittest und danach python simulation.py original.zip ausführen. Die SHA-256 der Eingabe ist festgelegt. CI vergleicht alle drei CSV-Dateien.
