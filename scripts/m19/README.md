# M19.01–10 · Interne Prüfung am 26. Dezember 2026

**ALGO 240 bleibt in der Forschung.** Von 1.000 USDT Startkapital aus erwirtschaftete das OKX-Modell im Jahr 271,87 USDT bei 39,26 % maximalem Rückgang. Der Beitrag der ersten 305 Tage lag bei −290,53 USDT, der der letzten 60 bei +562,40 USDT. Zuordnung nach Einstieg im durchlaufenden Konto. Ein separater Neustart für die letzten 60 Tage ergibt wie in MQ11 +637,59 USDT. Beide Fenster überschneiden sich vollständig mit dem Jahr.

## M19.08–09 · Gleiche 365 Tage und Wechsel der Volumenquelle

[Vorabplan #2606](https://github.com/Achi1984/meridian/issues/2606) · [Jahresergebnisse](annual.csv) · [OKX-Rekonstruktion](okx/README.md)

21.12.2025 bis 20.12.2026 UTC, je Börse 35.040 Viertelstunden und 1.095 Fundingzeitpunkte. Der Vorlauf umfasst die ersten 100 Kerzen. Der Binance-Jahreslauf in MQ09 endete bereits am 30. November und ist deshalb nicht direkt vergleichbar.

| Preise und Funding | Volumen | Trades | Netto USDT | Max. DD | Doppelte Kosten | Doppelt ohne Top 3 |
|---|---|---:|---:|---:|---:|---:|
| OKX | OKX | 180 | +271,87 | 39,26 % | +4,36 | −262,21 |
| OKX | Binance | 176 | −55,39 | 40,76 % | −262,02 | −480,51 |
| Binance | OKX | 175 | +304,38 | 38,27 % | +41,13 | −236,16 |
| Binance | Binance | 173 | −58,07 | 42,11 % | −261,58 | −481,17 |

Die Zusammensetzung der Einstiege ist entscheidend. In den ersten 305 Tagen lagen alle vier Varianten im Minus. Schon bei einfachen Kosten ohne die drei größten Gewinne bleiben sämtliche Jahresergebnisse negativ. Der Tausch ändert nur die Volumenreihe vor Berechnung des Medianverhältnisses. Zeitgleiche Datenverfügbarkeit beider Börsen ist eine Modellannahme. Keine historischen Ausführungsbelege.

## M19.01–07 · Betrieb und Kontrolle

- [Aktueller Abgleich](current.csv) aus 19 Quellen von M13.04. 65 Zeilen, davon 58 mit Datum 26.12. UTC und 14 mit Stresswert. Alle 20 Zeilen der Gruppe 01 Paper stehen in der Quelle auf fresh. Ein aktueller Bericht belegt keinen lückenlosen Betrieb. Der [historische Vergleich](inventory/README.md) umfasst 106 anders abgegrenzte Zeilen am 23.12. Die Differenz ist keine Anzahl abgeschalteter Bots.
- [Journal und Abrechnung](ledger.py) für lineare USDT-Kontrakte. Eindeutige Buchung je Lauf und Einstieg, signiertes Funding, Gebühren auf beide tatsächlichen Modellnominale. Erzeugt isolierte CSV-Dateien. Keine Migration von Botdaten. Die drei historischen Ranggruppen und die Überlappungsprüfung bleiben getrennt von den aktuellen Summen.
- [Betriebsprüfung und Osiris-Korrektur](health/README.md). Der Patch ist nicht ausgerollt. 52 Kurse waren veraltet. Ein Neustart des Sammlers ist ungeklärt.
- [Forschungsregister](registry.csv) mit Verantwortlichem, Quellen und Sperrzeit. [PR-Index](open_prs.csv) ist ein Schnappschuss der 147 vor der eigenen PR-Erstellung gefundenen offenen Entwürfe und PRs. Er ist kein Aktivierungsverzeichnis. Copilot-Zuweisung #2608 scheiterte mit HTTP 403. Die Kontrolle doppelter Reservierungen hat Codex übernommen.
- [Claude #2609](https://github.com/Achi1984/meridian/pull/2609) prüft Gebühren und Funding. [Claude #2604](https://github.com/Achi1984/meridian/pull/2604) prüft die Jahrespfade nach dokumentierter Angleichung der Ausstiegsgebühr in annual.py. Die Referenzen nutzen dieselben Eingaben. Sie validieren die Marktdaten nicht unabhängig.

## Messregeln

Unveränderte MQ11-Regel. Hoch der letzten abgeschlossenen Kerze mindestens 102 % des Opens vier Kerzen vor Einstieg, rote Kerze mit Schluss höchstens 99,5 % des Hochs und mindestens 1,5-fachem Medianvolumen gegenüber den vorigen 96 Kerzen. Kauf zum nächsten Open, Verkauf 16 Kerzen später vor einem möglichen neuen Kauf. Eine Position je Einzelkonto, Nominal höchstens 1.000 USDT und höchstens aktuelles Guthaben vor Gebühr. 7 bzw. 14 Basispunkte je Seite inklusive modellierter Slippage. Funding zum Open angenähert, Eintritt exklusiv und Austritt inklusiv. Drawdown auf Viertelstunden-Opens ohne Intrabar-Tiefs. Unvollständige letzte Trades separat als pending. Ohne Top 3 entfernt nur positive Ergebnisbeiträge, ohne Neubelegung. Ungehebelte Simulation, kein gemeinsames Portfolio, keine Parameteroptimierung.

## M19.10 · Übertragung auf andere Märkte

[Abdeckung](coverage.csv) · [Einzelkonten](results.csv) · [Paarvergleich](comparison.csv) · [Prüfsummen](inputs.csv)

22.10.–20.12.2026 UTC. 46 Altcoin-Reihen und BTC im selben OKX-Artefakt, davon 44 mit vollständigem Binance-Volumen. Für CRO, OKB und PI fehlten passende Dateien. Die Zuordnung erfolgt nach Symbol, PEPE und SHIB jeweils mit Binance-Präfix 1000. Eine konstante Volumenskalierung kürzt sich im Medianverhältnis heraus. Verglichen wird Eigenvolumen minus Fremdvolumen auf identischem OKX-Preis- und Fundingpfad. Keine Addition der Einzelkonten.

Über 44 Märkte war OKX-Volumen 19-mal besser, 22-mal schlechter und dreimal gleich. Median der paarweisen Differenz −0,09 USDT, bei doppelten Kosten −1,16 USDT. Ohne ALGO 18 besser, 22 schlechter, drei gleich. Bei normalen Kosten waren je 21 Konten positiv, bei doppelten 13 mit OKX und 15 mit Binance. Ohne die drei größten Gewinne und bei doppelten Kosten blieben vier bzw. drei positiv. Nur ETH und ENA waren unter diesem Stress bei beiden Volumenquellen positiv. Diese Beobachtung entstand nach Sichtung der Ergebnisse, ein neues unabhängiges Prüfintervall fehlt. Kein allgemeiner Volumenvorteil belegt.

## Reproduktion vor 2027

Python 3.12, curl und lokale Arbeitskopien. Alle Aufrufe aus scripts/m19. OKX-ZIP aus Actions-Artefakt 17409008188. Jahresdatei von [OKX](okx/README.md). Für Binance den [MQ15-Extraktor](https://github.com/Achi1984/meridian/tree/bce1fc4a4c83582bc2b0b1ee47e06f8caad749d1/scripts/mq15/venues) mit den 47 dort aufgeführten lokalen Quelldateien verwenden. Die Jahresläufe prüfen beide normalisierten Dateien gegen SHA-256. Referenzdateien aus #2604 und #2609 separat bereitstellen. Die Volumen-ZIPs sind lokale Hashbelege, keine unabhängige Bestätigung durch den Anbieter. Nur ein leeres Zielverzeichnis für die Downloads verwenden.

```sh
python vision.py /tmp/m19.zip /tmp/bvol
python replay.py /tmp/m19.zip /tmp/bvol /tmp/m19extra/annual.json /tmp/annual
python annual.py /tmp/m19extra/annual.json /tmp/binance.json /tmp/reference.py /tmp/annual
python verify.py /tmp/m19.zip /tmp/m19extra/annual.json /tmp/binance.json /tmp/ref/scripts/m19_reference/reference.py /tmp/annual
python -B -m unittest -q
(cd inventory && python -B -m unittest -q)
(cd health && python -B -m unittest -q)
```

Der lokale Vergleich mit #2609 ergab 7.854 übereinstimmende Journalzeilen einschließlich Wiederholungen in Kostenstufen und überlappenden Tests. Zusätzlich wurde die Gegenrichtung synthetisch geprüft. 1.408 Jahresbuchungen stimmten mit der angeglichenen Referenz #2604 überein. Das sind keine unabhängigen Handelsereignisse. 18 lokale Python-Tests, sechs Claude-Tests und sechs Node-Prüfungen bestanden.

Für current.py einen lokalen M13.04-Export übergeben. registry.py erwartet einen JSON-Export offener PRs als Listen mit Nummer, Erstellungszeit, Entwurfsstatus und Titel sowie den Pfad zur results.csv. Die historischen Bestände [Inventar](inventory/README.md) und [Betriebsprüfung](health/README.md) sind separat reproduzierbar. Keine automatische Anbindung an Paperbots. Sperrzeit 31.12.2026 23:00 UTC.
