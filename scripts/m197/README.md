# M19.59–68 · Was ALGO 2026 nach der vierten Stunde verlor

**Fünf Minuten warten und nach vier Stunden aussteigen bleibt die Kontrolle.** Die bedingte Verlängerung verbesserte die Mehrjahresbilanz erheblich. 2026 kostete sie nach dem verzögerten Einstieg 165,63 USDT. Die Variante mit steigendem Open Interest (OI) verdient weitere Beobachtung. Die Daten rechtfertigen keine Aktivierung.

[Vorabplan #2635](https://github.com/Achi1984/meridian/issues/2635) · [2026 einzeln](year2026.csv) · [Alle Konten](accounts.csv) · [Jahresbeiträge](annual.csv) · [123 Signale](signals.csv)

## M19.59 · Einstieg und Ausstieg getrennt

26.02.2022 bis einschließlich 20.12.2026 UTC, unveränderte ALGO-Signale aus [M19.49](../m196/README.md). Zeitpunkte ab Signal. Bei +5 Minuten erfolgt der Kauf zum Open der sechsten Minute. Die maximale Haltedauer verkürzt sich entsprechend um fünf Minuten. Bei der dynamischen Regel muss der Schluss nach 240 Minuten sowohl über dem jeweiligen Einstieg als auch über dem Schluss nach 210 Minuten liegen. Dann Verkauf bei 480 statt 240 Minuten. Jede Variante erhält 1.000 USDT, einen Platz, Einsatz höchstens 1.000 und höchstens verfügbares Kapital.

| Konto | Trades | Netto | Rückgang | 2026 | 14 bp | 14 bp ohne Top 5 Wochen |
|---|---:|---:|---:|---:|---:|---:|
| Sofort, 4 h (base) | 115 | +572,07 | 21,43 % | +73,08 | +406,24 | −149,16 |
| +5, 4 h (wait) | 115 | +650,83 | 17,15 % | +140,54 | +484,43 | −49,12 |
| Sofort, 4–8 h (extend) | 112 | +815,42 | 18,01 % | −79,49 | +657,31 | −55,85 |
| +5, 4–8 h (combo) | 112 | +938,28 | 14,36 % | −25,09 | +779,83 | +51,99 |

Alle Geldbeträge in USDT nach Funding und 7 Basispunkten je Seite inklusive modellierter Slippage, außer ausdrücklich 14 bp. Rückgang an Minuteneröffnungen und bei Abschluss, intraminütige Extreme können fehlen. Funding wie beim Vorgänger auf nominalen Terminen nach Einstieg bis einschließlich Ausstieg. Ohne fünf beste positive ISO-Einstiegswochen bzw. separat ohne drei größte positive Trades (no3), kein erneuter Kontolauf. Bei umsatzlosen Ausstiegen nächste Minute mit Umsatz. Verfügbarkeit der Schlussdaten und Ausführung zum nächsten Open sind Modellannahmen. lag=1 verschiebt bedingte Ausstiege um eine weitere Minute. Bei 14 bp ohne Top 5 Wochen bleiben dabei für combo +42,48, für oi +167,07.

## M19.60 und 65 · Warum das Ergebnis 2026 kippte

[Einzelbeiträge](review.csv) und [Zerlegung](diagnosis.csv). fixed ändert nur den Ausstieg auf den Einsätzen der jeweiligen Vierstundenkontrolle. other misst den Rest durch andere Einstiege und Positionsgrößen. Für den Vergleich der Kursverläufe zählen gemeinsame verlängerte Einstiege. Leerfelder kennzeichnen unbelegte Signale.

- Bei Soforteinstieg brachten die Verlängerungen 2026 −152,57 USDT Differenz. Bei +5 waren es −165,63. In beiden Fällen stammt die gesamte Differenz aus der Haltedauer. Gebühren und Funding verbesserten den Vergleich bei +5 zusammen um rund 0,26 USDT.
- Vor 2026 verschlechterten sich 13 von 34 gemeinsamen verlängerten Trades bei +5. 2026 waren es 9 von 11. Sechs zuvor profitable Abschlüsse wurden negativ. Die mediane Kursänderung von Stunde vier bis acht fiel von +0,36 % auf −0,80 %. Vom zwischenzeitlichen Hoch bis zum Ende gingen im Median 2,16 % verloren, zuvor 1,35 %. Die Hochs waren zum Entscheidungszeitpunkt unbekannt.
- 6. Dezember, Signal 16:45 UTC. Bei +5 wurden aus +14,01 nach vier Stunden −81,37 nach acht. Die Differenz von −95,38 erklärt rund 58 % des Nachteils. Ohne diesen Fall bleiben −70,25. BTC und ETH stiegen leicht, die Käuferanteile lagen über 50 %, aber nur einer der fünf Vergleichswerte stieg und das OI fiel um 2,07 %. Beide letztgenannten Filter hätten die Verlängerung vermieden. Dieser Einzelfall belegt keine allgemeine Ursache.
- Beim ursprünglichen Soforteinstieg kostete derselbe Fall 94,51 USDT. Ohne ihn blieben −58,06 Verlängerungsnachteil. Die Stichprobe erklärt die beobachteten Kontodifferenzen, eine gesicherte makroökonomische Ursache lässt sich daraus nicht ableiten.

## M19.61–64 und 66 · Welche Bedingungen helfen?

Jede Zeile ergänzt separat die Kombination aus +5 und dynamischer Haltedauer. Wenn die Zusatzbedingung fehlt, wird nach vier Stunden verkauft. Details zu [Marktdaten](MARKET.md) und [OI und Funding](INTEREST.md). Angaben in USDT.

| Zusatzregel | Verlängerungen | Netto | 2026 | 14 bp ohne Top 5 Wochen |
|---|---:|---:|---:|---:|
| BTC und ETH über 4 h positiv | 29 | +642,92 | +44,03 | −75,14 |
| Perpetual-Käuferanteil letzte 30 min > 50 % | 37 | +941,84 | −6,17 | +74,34 |
| Spot-Käuferanteil letzte 30 min > 50 % | 33 | +873,88 | +4,72 | +44,96 |
| Mindestens 3 von 5 Vergleichswerten positiv | 36 | +759,65 | +132,87 | +34,06 |
| ALGO stärker als Vergleichsmedian | 35 | +769,20 | −51,33 | −54,53 |
| OI steigt über 4 h | 26 | +1.013,42 | +105,05 | +168,15 |
| Letzte bekannte Fundingrate ≤ 0 | 18 | +760,69 | +40,85 | −58,17 |
| Nachgezogener Ausstieg ab Stunde 4 | 46 | +818,26 | +25,95 | +6,18 |

Beim nachgezogenen Ausstieg zählt der erste Minutenschluss mit logarithmischem Rückgang vom höchsten Schluss seit Minute 240 mindestens in Höhe der realisierten Volatilität der ersten 240 Minuten. Diese ist die Wurzel der Summe quadrierter Logrenditen ab dem ersten Open. Maximal bis Minute 480. Das Verfahren begrenzte den Verlust am 6. Dezember auf 26,51 USDT, gab insgesamt aber 120,03 USDT gegenüber combo ab.

## M19.67–68 · Gegenprobe

[Zufallsvergleich](random.csv) je Filter mit 10.000 zufälligen Zuweisungen gleicher jährlicher Anzahl unter den verlängerbaren Rohsignalen, Seed 2635. Isoliert je 1.000 USDT, inklusive überlappender Signale, kein Portfoliotest. Gemessen wird der zusätzliche Nettoertrag gegenüber +5 und fixer Vierstundenfrist. Der OI-Filter erzielte bei 28 ausgewählten Rohsignalen +296,70 gegenüber durchschnittlich +160,93 USDT bei Zufall. In rund 9,1 % der Zufallsziehungen war das Ergebnis mindestens ebenso gut (einseitig mit Plus-eins-Korrektur). Keiner der sieben Filter erreicht selbst ohne Mehrfachtestkorrektur 5 %. Das OI-Konto verlor 2023 40,82 USDT und lag 2026 um 35,49 USDT hinter dem einfachen Warten. Kein unabhängiger Zukunftstest.

Claudes erste Referenz #2636 wich auf 38 Pfaden ab, weil sie den Schluss bei 210 Minuten gegen den Einstieg prüfte. [Korrektur #2638](https://github.com/Achi1984/meridian/issues/2638) bestätigt alle 369 Entscheidungen für extend, combo und trail. Die unabhängige Abrechnung aus M19.58 prüft 4.972 Abschlüsse. Die Zuweisung #2637 an Copilot wurde mit HTTP 403 abgelehnt. Codex übernahm den Zufallstest. Keine Änderung an Paperbots. 2027 bleibt gesperrt.

### Reproduktion

Vor 2027 in Wien aus diesem Verzeichnis mit den Caches aus M19.49 und M19.45. Die Referenzen scripts/m19_reference und scripts/m197_corrected unter /tmp/ref bereitstellen. Das Journal entsteht lokal.

```sh
export PYTHONPATH=/tmp/ref
python -B interest.py
python -B -m unittest -q
python -B -m unittest discover -s /tmp/ref/scripts/m197_corrected -q
python -B study7.py /tmp/m197out
python -B diagnose.py /tmp/m197out
for f in diagnosis signals random review accounts annual year2026; do cmp "$f.csv" "/tmp/m197out/$f.csv" || exit 1; done
```
