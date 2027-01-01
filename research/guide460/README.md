# Guide460 · Folgeeinstiege, WLD-Risiko und Ausführung

[Vorabplan](PLAN.md) · [50 Einzelprüfungen](Ergebnisse.md) · [Archivabruf](https://github.com/Achi1984/meridian/actions/runs/53194110005)

**Keine Änderung am Betrieb.** In den Simulationen mit aktivem Einstieg und volatilitätsabhängiger Größe erzielt WLD allein 72,88 USDT. Beide ALGO-Beimischungen verringern dieses Ergebnis. Die Halbierung reduziert die Belastung durch Kosten. Bei deren Verdopplung verlieren sämtliche getesteten Portfolios. Die historischen Binance-USD-M-Daten wurden bereits für Entwicklung verwendet. Die 50 Auswertungen teilen Daten, darunter mehrere Teilgruppen und Kontrollrechnungen. Keine unabhängige Bestätigung oder Prognose.

## GT171–190 · Welche Folgeeinstiege verlieren?

[Guide410](../guide410) definiert die 20 ursprünglichen Märkte ab 2024 und zehn Transfermärkte ab 2022 bis November 2026 mit sechs ausgeschlossenen Marktjahren. Neu sind nur Einstiege im gefilterten Lauf, die im ursprünglichen Lauf zum selben Zeitpunkt beim selben Coin fehlen. Alle 419 Fälle haben BTC-Kurse aus [Guide210](../guide210) zu 322 verschiedenen Zeitpunkten. Verglichen werden die beiden bereits abgeschlossenen 4h-Schlusskurse im Abstand von sieben Tagen. Ab unter −2 %, Auf über +2 %, sonst Seitwärts. Früh bedeutet Stopp innerhalb der ersten sechs Kerzen. R misst das anfängliche Risiko mit Plankosten, Netto enthält Funding und 8 bp je Seite, 2× rechnet mit 16 bp. ex3 entfernt die drei besten Trades der jeweiligen Zeile.

- Bei fallendem BTC verlieren die 125 neuen Trades der ersten Gruppe 20,90 R, davon 17,61 R bei Shorts. Im Transfer entfallen 15,41 von 15,66 R Verlust auf Shorts. Shorts sind mit 113 von 125 und 70 von 77 auch deutlich häufiger. Daraus folgt kein höherer Verlust je Short in beiden Gruppen.
- VetoLong streicht nur neue Longs in BTC-Abwärtsphasen. Das hilft um 3,28 bzw. 0,25 R. VetoBeide streicht zusätzlich neue Shorts bei steigendem BTC und verschlechtert die Ergebnisse in beiden Gruppen gegenüber Replay. Es handelt sich um eine Zuordnung ohne weitere Nachbesetzung. Eine operative Unterscheidung würde die parallele Berechnung der ursprünglichen Strategie erfordern.

## LF131–150 · Weniger Risiko bei steigenden Schwankungen

WLD jeweils Januar bis November 2024–2026. Gleiche 1.211 Einstiege und [Gegenalarme](../guide410/README.md) aus BTC-Stundenbewegung und sinkendem Open Interest. Vol verwendet min(100, 0,5 / σ) USDT, bei σ = 0 genau 100. σ ist die Populationsstandardabweichung der letzten 48 abgeschlossenen einfachen Renditen auf 30 Minuten. Halb reduziert bei strikt höherer Streuung der jüngeren 24 gegenüber den älteren 24 Renditen um die Hälfte. Funding aus dem jeweiligen Haltedauerfenster, 11 bzw. 22 bp je Seite.

776 Halbierungen kosten gegenüber Vol 9,29 USDT. Bei doppelten Kosten sinkt der Verlust um 42,98 USDT. Die beiden Alarme bringen gemeinsam 6,16 USDT gegenüber Halb ohne Alarm. Δex1 lässt die beste einzelne Verbesserung weg. Dann bleiben 0,23 USDT. Der Effekt schwankt von +10,93 über −7,91 zu +3,14 USDT. Long und Short bezeichnen jeweils die Seite mit Alarm, die andere Seite handelt regulär weiter.

## PF111–120 · Gemeinsames Konto mit WLD

Jeweils ALGO 120 oder 240 mit BTC20 aus [Guide260](../guide260) plus WLD im selben Zeitraum. 1.000 USDT Start, keine Wiederanlage, höchstens 100 je Coin und 200 zusammen, keine parallele Doppelbelegung. Bei ALGO gilt die Größenregel auf 15-Minuten-Renditen. Alle Ausstiege bleiben auf den ursprünglichen Preisen und Zeiten, ohne zusätzliche Alarme. DD ist der größte Rückgang des realisierten Saldos. ex3 und Ende2× sind Endsalden. Nominal summiert ausgeführte Einstiegsbeträge.

Fix und Vol steigen aktiv ein. Passiv nutzt Vol und das [PF104-Modell](../guide410) mit 2 bp Abstand vom vorherigen Schluss. Das Limit darf am Open nicht kreuzen und muss in der ersten Minute strikt durchhandelt werden. Verpasste Signale verfallen. Adaptiv steigt bei wachsender Streuung aktiv ein, sonst passiv. Halb ergänzt die Halbierung bei aktivem Einstieg. Modellkosten 5 bp je passivem und 11 bp je aktivem Kauf oder Verkauf, Ausstiege immer aktiv. Finanzierung wie in Guide260. Minutenkerzen bilden Warteschlange, Tick-Rundung, Latenz und Teilausführungen nicht ab.

PF117 erreicht 1.044,56 USDT, davon −28,32 USDT aus ALGO 240. PF120 erreicht 1.025,66 USDT bei 39,99 statt 63,52 USDT Rückgang. Zugleich sinkt das kumulierte Einstiegsnominal von 92.184 auf 54.120 USDT. Das ist kein Vergleich bei gleichem Kapitaleinsatz. ALGO 240 liefert nur mit fixer Größe einen positiven Beitrag, ALGO 120 in keiner der fünf Varianten.

## Nachrechnung mit Python 3.12 im Forschungsordner

    python -m unittest -v
    python study460.py > Ergebnisse.md

Für einen Neuaufbau die Archivteile von Guide210 und Guide260 nach deren Anleitungen bereitstellen. Dann die 33 ALGO-Minutenarchive abrufen und die Ergebnisse gegen die im Repository gespeicherten Prüfsummen und CSV vergleichen.

    for y in 2024 2025 2026; do python fetch460.py "$y" > "part$y"; done
    python prepare460.py

Zusätzliche Gegenrechnung mit python cross460.py und separat bereitgestellten Referenzen aus [Claude #3720](https://github.com/Achi1984/meridian/issues/3720) als risk_ref.py sowie [Copilot #3723](https://github.com/Achi1984/meridian/blob/2306efff0a4cc6454dc286a422ffc69e0c5f1712/research/guide460-copilot/btc_ref.py) als btc_ref.py. Sie prüft die Größen auf 1.701 Signalen und die Phasenzuordnung an 322 Zeitpunkten.
