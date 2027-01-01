# Guide560 · 2 ATR, WLD und Ausführungskosten

[Vorabplan](PLAN.md) · [50 Einzelprüfungen und Zusatzdiagnose](Ergebnisse.md)

**Keine Aktivierung.** Der Filter verbessert beide historischen Gesamtsummen, schadet aber 2026 in beiden Gruppen. WLD-Gewinnsicherung verbessert die Gesamtsumme in keiner getesteten Variante. Das Auslassen von WLD-Gegensignalen spart Kosten und vermeidet Verluste. Bei doppelten Kosten bleiben alle zehn Portfoliovarianten negativ.

Die BTC-Phase beruht auf zwei abgeschlossenen 4h-Schlusskursen aus [Guide210](../guide210) im Abstand von 42 Kerzen. Der jüngste Schluss liegt am oder vor dem Einstieg. Unter −2 % gilt Ab, über +2 % Auf, einschließlich der Grenzen Neutral. Eine sofortige Ausführung am Folge-Open unterstellt keine zusätzliche Rechenlatenz. Mehrfach verwendete Binance-USD-M-Historie, keine unabhängige Bestätigung. R bezeichnet das anfängliche Risiko mit Plankosten. 2× verdoppelt Gebühren und Slippage, Funding bleibt historisch. ex3 entfernt die drei besten Trades jeder Zeile.

## GT211–230 · Was folgt auf eine Sperre?

Die 20 ursprünglichen Märkte ab 2024 und zehn weiteren Märkte ab 2022 mit sechs fehlenden Marktjahren enden im November 2026. Für alle 104 Marktjahre laufen die ursprüngliche Trendstrategie und die Variante mit Schlusskurs- und Abstandsfilter aus [Guide410](../guide410) als Referenzen. Die erste liefert nur die Information, ob zum selben Zeitpunkt ein Einstieg stattfindet. Das lässt sich mit einer parallel geführten Simulation aus bis dahin bekannten Signalen bestimmen. Die zweite ist die Vergleichsbasis der Tabelle. Alle 3.060 Trades nach Zeit, Richtung, Frühstopp, Netto und Kostenstress abgeglichen.

Die neue Variante prüft nach einer Sperre ab der nächsten Kerze wieder alle Signale. Sie sperrt nur Shorts ohne zeitgleichen ursprünglichen Einstieg, wenn BTC fällt und der Schlusskurs des Coins in sechs abgeschlossenen 4h-Kerzen mindestens zwei ATR verloren hat. ATR ist der einfache Mittelwert der letzten 20 True Ranges. Früh bedeutet Stopp in den ersten sechs Kerzen. Funding und 8 bzw. 16 Basispunkte je Seite wie im Vorlauf.

- Alt verbessert sich von 215,42 auf 239,20 R. 78 ursprüngliche Sperren vermeiden 29,72 R Verlust, zehn nachrückende Trades kosten 5,94 R.
- Transfer verbessert sich von 181,89 auf 193,22 R. 56 Sperren vermeiden 14,36 R Verlust, acht nachrückende Trades kosten 3,02 R. Die Frühstoppquote steigt leicht auf 24,70 %.
- Insgesamt werden zusätzlich 91 neue Signale abgewehrt. Der Nettoeffekt 2026 beträgt −10,42 bzw. −0,41 R. Das Kriterium fiel bereits in [Guide510](../guide510) auf denselben Daten auf. Die Jahreszeilen 2024–26 bilden im Transfer nur einen Teil des Zeitraums ab.

changes.csv enthält die Differenzen zu Guide410. Bei veto kennzeichnen die zwei Folgefelder, ob das Signal im Vergleichslauf und im neuen Lauf möglich war. Bei add und remove stehen dort Endzeit und Richtung.

## LF171–190 · Gewinnsicherung im vollständigen Verlauf

WLD jeweils Januar bis November 2024–26. Die 1.211 Basistrades einschließlich ihrer dynamischen Größen stimmen mit [Guide460](../guide460) überein. 30m-Ausbruch über 48 Kerzen, Stopp 2 %, Ziel 6 %, Gegensignal oder 24 Stunden. Nominal min(100, 0,5 / σ) USDT aus der Populationsstandardabweichung der letzten 48 einfachen Renditen, bei σ = 0 genau 100. Funding zum Open angenähert, 11 oder 22 bp je Seite.

Erst nach einem Schluss mit mindestens 2 % Kursgewinn greift der neue Stopp ab der nächsten Kerze. flat zieht auf Einstieg, lock sichert 1 % vor Kosten. phase sichert 1 % in neutraler oder gegenläufiger BTC-Phase. Die Einstiegsphase bleibt fest. longer verlängert nur die Zeitgrenze auf 48 Stunden. Stopp vor Ziel, Lücke zum schlechteren Open. Ein früherer Ausstieg kann neue Einstiege ermöglichen. wld.csv fasst identische Trades der jeweiligen Varianten zusammen.

phase verbessert bei fallendem BTC den Beitrag um 43,09 USDT, kostet aber in neutralen und steigenden Phasen zusammen 53,10 USDT. In Summe bleiben 62,88 statt 72,88 USDT. Die Beiträge umfassen auch Unterschiede der Folgeeinstiege.

**Nachträgliche Diagnose.** Die 326 neutralen Einstiege aus LF181 liefern bei doppelten Kosten +59,72 USDT. Ohne die drei besten Trades je Jahr bleiben 2024 −7,88, 2025 +18,40 und 2026 +0,71 USDT. Dies ist eine Teilgruppe des vollständigen Laufs. Eine eigenständige Strategie nur für neutrale Phasen würde einen neuen Verlauf und eine unabhängige Prüfung erfordern.

## PF131–140 · Geringere Kosten und entgangene Ergebnisse

Die Referenzen PF121 und PF128 aus [Guide510](../guide510) verwenden 1.000 USDT Start pro Jahr, fixe Vorjahresnominale je Testjahr 2025 und 2026, jeweils Januar bis November. WLD allein mit 60,31 bzw. 32,96 USDT je Einstieg. In Kombination mit BTC wird das jeweilige Nominal beider Strategien halbiert. DD misst den Rückgang des realisierten Saldos. Die PF-Größen und Zeiträume unterscheiden sich von LF.

Gegenrichtung heißt Long bei Ab oder Short bei Auf. halb reduziert diese WLD-Positionen um 50 %, aus lässt sie weg, mix versucht nur diese passiv. passiv versucht alle WLD-Einstiege passiv. BTC bleibt aktiv. Bei einer Sperre oder nicht gefülltem Limit bleibt der Platz ungenutzt. Originale Ausstiegsmarken und Signale bleiben bestehen. Die passive Variante übernimmt die erste Minute aus [PF104](../guide410), 2 bp Abstand vom vorigen Schluss, kein Kreuzen am Open und strikter Durchhandel. Keine Nachorder. Modellkosten 5 bp am passiven Einstieg, sonst 11 bp je Seite. Historische Minutenkerzen garantieren keine Füllung. Teilfüllungen und Warteschlange bleiben offen.

Brutto enthält Funding. MissPnL und SkipPnL zeigen den aktiven Nettobeitrag der verpassten und gesperrten Trades. Ersparnis bezieht sich auf die aktive Basis und enthält die Wirkung geringeren Umsatzes. Die 218 ausgelassenen Gegensignale in PF133 sparen 22,47 USDT Kosten und vermeiden 15,90 USDT Bruttoverlust. PF134 spart 35,24 USDT, verpasst jedoch 190 Trades mit zusammen +41,89 USDT aktivem Netto. Die günstigere Ausführung allein reicht hier nicht.

## Reproduktion mit Python 3.12 im Studienordner

    python -m unittest -v
    python study560.py > Ergebnisse.md

Für einen Neuaufbau die Archivteile von Guide210, Guide260 und Guide410 gemäß deren Anleitungen herstellen. python prepare560.py schreibt beide CSV-Dateien neu. Optional prüft python cross560.py mit separat bereitgestellten Referenzen [veto_ref.py aus Claude #3756](https://github.com/Achi1984/meridian/issues/3756) und [cost_ref.py von Copilot #3758](https://github.com/Achi1984/meridian/blob/25eb0dd3da423a402ed26941f54735a702f469d6/research/guide560-copilot/cost_ref.py) die Schwelle und Kostenzerlegung.
