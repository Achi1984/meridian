# Meridian V12.109–114 · Ergebnisse vom 21.12.2026

**Keine der 36 Varianten mit Kontosperre lief ohne dauerhaften Halt bis zum Ende.** Alle erreichten die Grenze von 15 % Rückgang. Die adaptive Positionsgröße mildert einzelne Verluste, garantiert aber keine Kontogrenze. Das bestehende Portfolio blieb unverändert.

[Vergleich mit beiden Einzeljahren](RESULTS.md) · [360 Rechnungen](results.csv) · [Verlustursachen](causes.md) · [Handelspausen](halts.csv) · [Abhängigkeit von einzelnen Coins](focus.csv) · [Abgleich der zehn Bilder](DESK.md)

## Interpretation

Der Vergleichszeitraum reicht von Dezember 2024 bis einschließlich November 2026. Je 5.000 virtuelle USDT. Das Verfahren ist explorativ. Varianten wurden auf denselben Daten verglichen und teilweise erst nach früheren Auswertungen entwickelt. Die Ergebnisse sind kein Nachweis künftiger Renditen.

1. Die früheren +8.747,28 USDT im statischen Top-50-Maker-Test mit Volumenfilter werden bei historischer monatlicher Auswahl zu −4.210,45 USDT. Die Körbe unterscheiden sich in Auswahlzeitpunkt, Zusammensetzung und Häufigkeit des Wechsels. Die Differenz lässt sich nicht allein einem Faktor zuschreiben.
2. Im Umsatzkorb verlieren beide Richtungen. Die gespiegelte Maker-Short-Regel erzielt +8.058,47 USDT Kursbeitrag. Sie zahlt 7.735,27 USDT Funding und 5.322,76 USDT Handelskosten. Die Short-Taker-Variante mit Kontogrenze erzielte +2.975,49 USDT, wurde aber am 22.02.2025 dauerhaft angehalten. Bei neuem Start im zweiten Jahr ergaben sich −406,81 USDT.
3. Der stärkste Unterschied zwischen den Altersgruppen liegt bei den Shorts. Vier Varianten blieben ohne dauerhafte Sperre auch bei doppelten Handelskosten positiv. Alle vier betreffen jüngere Mitglieder des historischen Kapitalisierungskorbs. Die Gruppe umfasst je Monat nur null bis sechs verfügbare Märkte. Im November 2026 erfüllte kein Mitglied die Altersregel. Insgesamt trugen 19 unterschiedliche Coins zu Maker-Short-Abschlüssen bei.
4. Bei jungen Coins erzielten Maker-Shorts ohne vorzeitigen Stop +3.060,38 USDT bei 39,15 % Rückgang. Mit variabler Größe und Stop blieben +1.519,76 USDT bei 22,35 % Rückgang. Die jeweils drei besten Coins wurden nachträglich entfernt und die freigewordenen Plätze neu vergeben. Ohne MYX, XPL und BEAT verbleiben beim festen Ausstieg +903,11 USDT, bei doppelten Kosten −35,12. Beim adaptiven Ausstieg ohne TRUMP, PUMP und WIF verbleiben +409,80 und bei doppelten Kosten −549,89. Diese Nachprüfung misst Konzentration und ist keine neue Einstiegsregel.

## Reproduktion und Grenzen

[Methode und Modellannahmen](https://github.com/Achi1984/meridian/blob/7c06223c7f265de33047448743ebdbdc4222ca7d/scripts/lab114/README.md) · [Code](https://github.com/Achi1984/meridian/tree/7c06223c7f265de33047448743ebdbdc4222ca7d/scripts/lab114) · [Historische Ranglisten](https://github.com/Achi1984/meridian/blob/7c06223c7f265de33047448743ebdbdc4222ca7d/scripts/lab114/cap50.json) · [Monatliche Abdeckung](coverage.csv)

Der Rückblick simuliert Maker-Ausführungen anhand von Kerzen. Er enthält keine Liquidationslogik und keine historischen Warteschlangen. Ein negatives Endkapital bei extremen Short-Verlusten ist ein rechnerisches Scheitern. Stress hält Ausführungen und Größen fest. Die Altersgrenze bezieht sich auf das Aufnahmedatum bei CoinMarketCap. Ungleiche Gruppengrößen, die Abhängigkeit von einzelnen Coins und die Mehrfachauswahl begrenzen die Aussagekraft.

Die Zusatzskripte audit114.py und focus114.py verwenden die Module und den Python-Suchpfad des genannten Quellstands. Aufruf jeweils mit Datenverzeichnis und Zielverzeichnis als Argumenten. In halts.csv steht der letzte Abschluss oder Bewertungszeitpunkt in UTC. Nur halted=1 kennzeichnet einen endgültigen Stopp. In focus.csv bezeichnet removed die ausgelassenen Coins. Die bei Originalbelegung erzielten Einzelbeiträge unterscheiden sich vom Effekt einer vollständigen Neuberechnung.

## Wie empfindlich ist die Altersgrenze?

Die Hauptauswertung verwendet 365 Tage seit Aufnahme bei CoinMarketCap. Diese nachträgliche [Zusatzprüfung](age.csv) ändert nur den Grenzwert. Maker-Shorts im monatlichen Kapitalisierungskorb über 24 Monate, netto in USDT.

| Alter unter | Feste 480 Minuten | Mit Stop und variabler Größe |
|---|---:|---:|
| 180 Tagen | +521,99 | +480,06 |
| 270 Tagen | −33,48 | −360,72 |
| 365 Tagen | +3.060,38 | +1.519,76 |
| 450 Tagen | +1.338,57 | +1.657,04 |
| 540 Tagen | +67,64 | +713,72 |

Der Vorteil ist empfindlich gegenüber dem Grenzwert. Ein zukünftiger Test sollte die Grenze vorab festschreiben und die Regel auch bei schwachen Ergebnissen beibehalten. age114.py verwendet denselben Aufruf wie focus114.py. Die drei Zusatzrechnungen zu Handelsstopps, Einzelbeiträgen und Altersgrenzen liefen separat vom GitHub-Vergleich der sechs Hauptdateien.

Bei den Handelskosten sind 0,07 % pro Taker-Ausführung einschließlich angenommener Slippage und 0,02 % pro Maker-Einstieg angesetzt. Es gibt keine zusätzliche Schätzung für den Einfluss großer Orders. Die Spalte Sperre erfasst den endgültigen Stopp. Vorübergehende Tagespausen stehen in halts.csv unter daily und in results.csv unter daily_halts.
