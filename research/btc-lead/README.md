# BTC01 · Hat BTC einen handelbaren Vorsprung?

[Vorab festgelegt in #3499](https://github.com/Achi1984/meridian/issues/3499). Ein einziger Test für 2024. Eine Studie zu [Handelsspannen bei Bitcoin](https://doi.org/10.1016/j.frl.2019.08.011) motiviert die Regelklasse. Die 20 Tage sind eine Designentscheidung. Weder die Spanne noch die Haltedauer wurden optimiert. Die Historie wurde bereits für andere Forschung verwendet.

## Ablauf

319 Tagesreihen aus TS41, Binance USD-M, 26.09.2023 bis 07.01.2025. Tageseröffnung jeweils 00 UTC. Liegt BTC strikt über bzw. unter den vorigen 20 Eröffnungen, entsteht ein Long- bzw. Short-Signal. Einstieg am folgenden Tagesanfang, Ausstieg drei Tage später. Erst am Ausstiegstag ist ein neues Signal möglich. Gleichzeitige Signale sind ausgeschlossen.

Je Termin bis einschließlich Vortag 90 vollständige Tagesrenditen und 30 vollständige Tagesumsätze mit Median ≥10 Mio. USDT. BTC, Indizes, USDC und vorsorglich der ehemalige Stablecoin USTC ausgeschlossen. USTC war bei der ersten Auswertung noch in der breiten Kontrolle, nie im Top-5-Korb. Positives Beta, absteigend nach Pearson-Korrelation, dann Beta, dann Symbol alphabetisch. Fünf gleiche Margins. [Auswahl](picks.csv) und [Modellrenditen als Dezimalzahlen](trades.csv). Die Archivabdeckung kann frühere Delistings auslassen.

## Gleichlauf und Folgetag

[Abhängigkeit](dependence.csv) zeigt getrennt je Halbjahr und insgesamt Tage mit ausreichendem vorausgehendem Umsatz, mindestens 90 gültige Paare. Nur deskriptiv. Beta ist die Steigung der gleichzeitigen Tagesrenditen mit freiem Achsenabschnitt, auch getrennt für positive und negative BTC-Tage. Folgetag korreliert die heutige BTC-Rendite mit der nächsten Altcoin-Rendite. Kein kausaler Nachweis.

| Kontrakt | Tage | Korrelation | Beta | Beta aufwärts / abwärts | Folgetag |
|---|---:|---:|---:|---:|---:|
| ETH |366|0,795|0,97|0,93 / 1,06|−0,033|
| DOGE |366|0,776|1,50|1,49 / 1,48|+0,011|
| SOL |366|0,747|1,16|1,07 / 1,16|−0,115|
| STX |366|0,741|1,51|1,51 / 1,17|−0,142|
| 1000PEPE |366|0,627|1,92|1,96 / 1,43|−0,024|
| 1000BONK |366|0,638|1,83|1,88 / 1,58|+0,002|
| ALGO |365|0,581|1,11|0,77 / 1,28|−0,081|

Höchste Betas bei kürzerer Abdeckung haben TURBO (2,12 bei 186 Tagen), WIF (2,07 bei 319) und MYRO (2,02 bei 272). Die Rangliste verwendet im Rückblick bekannte Daten. Kein Handel dieser nachträglich ermittelten Sieger.

## Kosten, Hebel und Verluste

[Ergebnisse](summary.csv) bei Einsatz des ganzen Modellkontos, Wiederanlage nach jedem Ausstieg. 11 Basispunkte je Seite inklusive Slippage auf Ein- und Ausstiegswert, ungünstiges Funding 1 Basispunkt pro 8 Stunden auf den Einstieg, beides im Stress verdoppelt. Lineare isolierte Teilkonten, Totalverlust des Teilbudgets bei fehlendem Preis oder Restwert nach Kosten ≤0,5 % des aktuellen Nominalwerts an einer Tagesmarke. Keine Intraday- oder Markpreisdaten, keine Finanzierungshistorie. Echte [Liquidation](https://www.okx.com/en-eu/help/liquidation-faq) hängt vom Handelsplatz und der Position ab. Tagesdaten können frühere Barrieren übersehen. Rückgänge nur an Trade-Enden. Nach Kontoverlust bleibt die Kurve bei null. Ereigniszähler enthalten alle hypothetischen Signale.

| Hebel | 30 Long | 17 Short | kombiniert | maximaler Rückgang | Barrieren von 235 |
|---|---:|---:|---:|---:|---:|
|1×|−10,76 %|−11,77 %|−21,27 %|65,78 %|0|
|3×|−71,82 %|−41,37 %|−83,48 %|98,14 %|1|
|5×|−98,27 %|−64,35 %|−99,38 %|99,98 %|7|
|10×|−100 %|−96,82 %|−100 %|100 %|41|

1× im ersten Halbjahr +31,51 %, im zweiten −40,13 %. 26 von 47 Körben gewannen. Unter doppelten Kosten insgesamt −32,04 %. BTC allein −14,05 %, breites Universum −49,75 % mit 14 Datenlücken bei 8.259 Teilpositionen, Top 5 ohne Lücken. Beim 10×-Signal vom 24.08. trafen alle fünf Positionen die Modellbarriere.

[Viertel-Kelly](sizing.csv) schätzt je Hebel und Kostensatz vor jedem Einstieg aus allen vorher abgeschlossenen Korbergebnissen das Maximum des mittleren log(1+f·R) für f zwischen null und eins. Ein Viertel davon dient als Margin. Nach 30 Signalen bleiben 17 Vergleiche ab frischem Start. 3×, 5× und 10× verlieren 6,83 %, 8,15 % und 12,33 %. Weniger Verlust als mit festen 25 % Margin, mehr Verlust als mit gleichem durchschnittlichem Kapitaleinsatz. Letzterer ist nur nachträglich bekannt. Keine Freigabe. Ein kürzerer Vorlauf bleibt ungeprüft und braucht zeitlich feinere unabhängige Daten.

## Reproduktion

Im vollständigen Checkout in research/btc-lead mit Python 3.11+, pandas und NumPy `sh run.sh --from-clone`. Bei bereits lokal vorliegenden geprüften Archiven genügt `sh run.sh`. Acht Tests. Optionale Gegenrechnung mit [Copilot #3502](https://github.com/Achi1984/meridian/pull/3502), Stand 07e7080c3ec9e2b6ca206d104d4ccfa2343f87b8, Modul breakout_ref auf PYTHONPATH und `python check_refs.py`. Alle 47 Termine und Richtungen identisch, fünf Referenztests bestanden.
