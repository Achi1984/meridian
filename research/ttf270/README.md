# TTF241–270 | Tägliche Beschleunigung vor Ausbrüchen

[Vorabplan #3905](https://github.com/Achi1984/meridian/issues/3905) auf #3903. Ergebnis für bekannte Entwicklungsdaten 2022–2026. Die Kombination aus Beschleunigung, Kaufdruck und engerer Spanne liefert in keiner der beiden Gruppen einen belastbaren Handelsvorteil. Keine Freigabe. TTF135 und laufende Konten bleiben unverändert.

## Signale und Messung

- TTF241–245 vergleicht jeden Tag zwei aufeinanderfolgende Siebentagesrenditen. Pro Woche wird die einfache BTC-Rendite von der Coin-Rendite abgezogen. Der jüngste Abstand muss positiv und größer als der vorherige sein. Auch der Coin muss gestiegen sein.
- TTF246–250 verlangt zusätzlich mehr USDT-Umsatz als in den vorherigen sieben Tagen und einen Anteil aggressiver Käufer am jüngsten Siebentagesumsatz von über 50 %. Das ist eine Auswertung der ausführenden Marktseite. Sie misst keinen Nettozufluss.
- TTF251–255 verlangt zusätzlich eine kleinere relative Handelsspanne (höchstes Hoch geteilt durch tiefstes Tief minus eins) als in den vorherigen sieben Tagen. Der letzte Schluss darf noch nicht über dem höchsten Hoch der vorangegangenen 20 Tage liegen. Die Bezeichnung Akkumulation ist eine Hypothese über das beobachtete Muster.
- TTF256–260 zählt den ersten Tagesschluss über diesem eingefrorenen Hoch in den folgenden sieben Tagen. Bei den Vergleichsregeln werden für die Ausbruchsquote nur vor dem Ausbruch liegende Einstiege gezählt.
- TTF261–265 prüft zusätzlich, ob der Coin vom Einstiegs- zum Ausstiegs-Open gestiegen ist und BTC übertroffen hat. Ein Wechsel bezieht sich auf den Tagessieger des Vortags, einschließlich Tagen ohne Signal. Open Interest der jeweiligen USD-M-Kontrakte um 23:55 UTC zwei Tage vor dem Einstieg gegen neun Tage davor dient nur zur Diagnose. Für SOL am 17.12.2023 fehlte der Vergleichswert vom 08.12.2023. Der Trade bleibt im Ergebnis.
- TTF266–270 vergleicht Gebühren, Verzögerung, Konzentration und BTC. Je Variante und Gruppe genau ein separates Spotkonto mit 1000 USDT ohne Hebel. Bei freiem Konto gewinnt die größte positive Beschleunigung, bei Gleichstand die Reihenfolge der Gruppe. Alle Merkmale enden vor dem Einstieg. Kauf am nächsten UTC-Open und Verkauf sieben Tage später. Kein vorzeitiger Ausstieg. Am Verkaufs-Open darf erneut gekauft werden, dann fallen beide Gebühren an. Identische Signaltermine bis 23.12.2026 für alle Kostenläufe. BTC mit denselben Handelszeiten und Gebühren. Volle Wiederanlage, Cash unverzinst, Drawdown nach Tagesschluss. Preise sind Modell-Opens ohne Orderbuchnachweis.

## Historische Ergebnisse

Ursprüngliche Gruppe ETH, SOL, XRP, ADA, BNB. Zweite Gruppe LTC, LINK, DOT, ATOM, BCH. Beide rückblickend festgelegt. Die Tagesstudie läuft unabhängig von der TTF135-Wochenfreigabe. Kein direkter Vergleich der Kapitalverläufe mit TTF135.

| Gruppe und Regel | Trades | Ende bei 7 bp | BTC zeitgleich | Rückgang | 21 bp | 21 bp + 24 h |
|---|---:|---:|---:|---:|---:|---:|
| Original Beschleunigung | 209 | 1652,25 | 400,05 | −80,26 % | 920,29 | 1008,65 |
| Original mit Kaufdruck | 119 | 579,84 | 491,58 | −69,39 % | 415,53 | 329,57 |
| Original Akkumulation | 58 | 303,79 | 576,01 | −72,43 % | 258,25 | 191,91 |
| Zweite Gruppe Beschleunigung | 201 | 154,44 | 619,32 | −91,30 % | 87,97 | 54,35 |
| Zweite Gruppe mit Kaufdruck | 116 | 261,40 | 1092,94 | −76,81 % | 188,90 | 186,81 |
| Zweite Gruppe Akkumulation | 56 | 334,02 | 732,81 | −70,37 % | 285,55 | 275,84 |

Kosten je Seite in Basispunkten, Endstände in USDT. In der Originalgruppe blieben ohne die drei größten Beschleunigungsgewinne rechnerisch 398,80 USDT. Diese drei Trades waren SOL am 08.01.2023 sowie ADA am 07.12.2023 und 10.11.2024. Entfernt wurden die Renditefaktoren ohne erneute Handelsentscheidungen.

## Vorlauf und Fehlsignale

20 von 58 bzw. 12 von 56 Einstiegen gingen einem Ausbruch voraus. Unter diesen Treffern betrug der Median bis zum Ausbruch zwei bzw. 3,5 Tage. Nur 12 bzw. 8 Ausbrüche ergaben am festgelegten Ausstieg eine positive Nettorendite. 15 von 58 bzw. 16 von 56 stiegen und übertrafen BTC. Bei steigendem OI waren es 8 von 37 bzw. 10 von 31. Für eine zusätzliche Handelsregel reicht das nicht.

Ergänzende nachträgliche Diagnose in matched.json. Nur Tage, an denen gleichzeitig Kandidaten mit und ohne Verengung bei sonst erfülltem Kaufdruck vor einem Ausbruch vorlagen. Pro Tag gleich gewichtete Mittel je Gruppe, anschließend Tagesmittel. Die engere Gruppe erreichte im Original auf 28 Tagen +3,57 Prozentpunkte Ausbruchsquote und −1,46 Punkte Bruttorendite relativ zur weiteren Gruppe. Im zweiten Korb auf 26 Tagen −8,33 bzw. −0,93 Punkte. Überlappende Fenster, keine unabhängigen Versuche.

## Reproduktion

Python 3.11+ in research/ttf270. Ohne Kursarchive laufen `python -m unittest` und `python audit270.py`. Für die vollständige Auswertung elf Vergleichsdateien wie in ../ttf180 in data/ bereitstellen. `python study270.py` und `python compare270.py` laden mit curl die öffentlichen Binance-Vision-Archive. Tagesarchive für Dezember 2026, sonst Monatsarchive. Historische Revisionen können Ergebnisse verändern. Keine externen Roharchive im PR.

Alle 20427 Tageskerzen (einschließlich Dezember 2021 als Vorlauf) stimmten bei Eröffnung und Schluss mit den Cubrik-Referenzdateien überein. Elf Tests bestanden. Unabhängige Nachrechnung bestätigte bei allen 759 Trades Datum, Coin, Ausbruchstag und BTC-Vergleich. Copilot #3908 bestätigte 4554 Gebührenrechnungen. Claude-Auftrag #3907 separat. trades.csv enthält die 7-bp-Einstiege mit Merkmalen, daily.csv zwölf Kontokurven, results.json alle 36 Kontorechnungen, Datenabdeckung und Prüfsummen.
