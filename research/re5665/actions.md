# RE60 · Vier Übernahmen im Aktienkorb

[Abrechnung](stock_flags.csv) · [konservative Ausfallrechnung](stock_missing_stress.csv) · [Code](momentum.py)

In der ersten Rechnung wurden fehlende Verkaufs- oder Schlusskurse als vollständiger Verlust erfasst. Vier Fälle waren Übernahmen. Die Kontrollrechnung mit vollständigem Verlust bleibt erhalten. Die Korrektur beruht auf den Transaktionsbedingungen, die Aktienauswahl bleibt identisch. Bei allen vier Titeln entsprach der letzte bereinigte Schluss dem unbereinigten Schluss des Archivs.

| Titel | Behandlung |
|---|---|
| GMCR | [92 USD bar pro Aktie](https://www.sec.gov/Archives/edgar/data/909954/000110465916102088/a16-5728_1ex99d1.htm) am 03.03.2016 |
| ARG | [143 USD bar](https://www.airliquide.com/group/press-releases-news/2016-05-23/air-liquide-completes-acquisition-airgas) am 23.05.2016 |
| ANDV | [MPC-Bericht](https://www.sec.gov/Archives/edgar/data/1510295/000151029519000014/mpc-20181231x10k.htm). Am 01.10.2018 gewichtete Näherung aus 22,9 Mio. bar abgefundenen Aktien zu 152,27 USD und 128,2 Mio. in je 1,87 MPC-Aktien umgewandelten Stücken. MPC zur Eröffnung 81,61 USD. Umwandlungserlös für die gleichzeitige Neuanlage gesperrt. |
| APC | [Occidental-Bericht](https://www.sec.gov/Archives/edgar/data/797468/000079746820000004/oxy10k12-31x2019.htm). Am 09.08.2019 je 59 USD und 0,2934 OXY-Anteile. Der resultierende Bestand liegt unter einer Aktie. Bewertung zum angegebenen Ausgleich für Bruchteile von 46,31 USD. |

Die individuelle Wahl, Rundung und Wertstellung bei einem tatsächlichen Broker ist unbestätigt. Der Fall ANDV ist eine Schätzung, kein nachgewiesener Verkauf. Die Basissimulation ergibt früh +56,50 USD, bei vollständiger Abschreibung −642,80 USD. Der Unterschied ist durch Wiederanlage pfadabhängig. Kein Fall im späteren Fenster. Das frühe Ergebnis ist entsprechend unsicher.
