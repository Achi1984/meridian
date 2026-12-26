# M19.46 · Gilt die ALGO-Beobachtung auch für andere Märkte?

**Keine belastbare Übertragung.** Bei 14 Basispunkten je Seite blieben SOL und DOGE im Plus. XRP und ADA verloren mit Filter in jedem Jahr. Alle vier neuen Märkte fielen selbst bei 7 Basispunkten unter null, wenn man je Markt die drei besten Abschlüsse oder separat die fünf besten Wochen entfernte. Der Filter verkürzt die investierte Zeit erheblich. Ein geringerer Verlust gegenüber der Basis allein belegt daher keinen Prognosevorteil.

Ergebnisse in USDT nach Funding und den jeweils angegebenen Kosten je Seite.

| Markt | Abschlüsse mit Filter | Basis 7 bp | Filter 7 bp | Basis 14 bp | Filter 14 bp | Filter 14 bp ohne Top 3 | Filter 14 bp ohne Top 5 Wochen |
|---|---:|---:|---:|---:|---:|---:|---:|
| SOL | 32 | −322,84 | +193,60 | −645,63 | +148,64 | −109,39 | −157,58 |
| XRP | 53 | +92,33 | −150,40 | −385,21 | −213,40 | −376,39 | −431,10 |
| ADA | 82 | −395,66 | −255,24 | −725,72 | −336,38 | −466,81 | −508,27 |
| DOGE | 72 | −518,57 | +124,13 | −798,83 | +22,92 | −148,99 | −239,72 |
| ETH | 19 | +124,43 | +54,19 | −217,96 | +27,53 | −60,18 | −63,48 |
| ENA | 73 | +196,82 | −44,81 | −317,22 | −145,84 | −359,60 | −725,10 |

## Versuchsaufbau

Vor Auswertung dieser Übertragung standen SOL, XRP, ADA und DOGE für den Mehrjahrestest fest. Alle vier haben lange, synchronisierte Historien an beiden Handelsplätzen. ETH und ENA dienen der Rechenkontrolle. Ihre bereits bekannten Ergebnisse aus [M19.24](../../m193/README.md) zählen nicht als neue Evidenz. Die Schlussperiode war aus früheren Untersuchungen bekannt. Die Märkte können von denselben Ereignissen beeinflusst sein.

Die Basis verwendet [MQ11](../../m19/replay.py) auf OKX-USDT-Swaps. Der Zusatzfilter erfordert in der letzten abgeschlossenen Viertelstunde bei Binance einen aggressiven Kaufanteil über 50 % am USDT-Perpetual und höchstens 50 % am Spotmarkt. Beide Volumina müssen positiv sein. Kein Parameter wurde je Coin angepasst.

Wie in [M19.24](../../m193/experiment.py) läuft pro Markt, Regel und Kostensatz ein eigenes Konto mit 1.000 USDT Startkapital und maximal 1.000 USDT je Position. Einstieg zum nächsten OKX-Eröffnungskurs, Ausstieg nach vier Stunden. Bereits belegte Konten überspringen weitere Signale. Funding wird während der Haltedauer bis einschließlich Ausstieg gebucht. Die Kosten betragen 7 oder 14 Basispunkte je Seite. Das Modell unterstellt sofort verfügbare Abschlussdaten und eine Ausführung zum Eröffnungskurs. Die gemessenen Konten sind kein gemeinsames Portfolio.

- [Konten](outcomes.csv) zeigen Nettoergebnis in USDT, maximalen Rückgang in Prozent auf Basis der Viertelstundeneröffnungen, Anzahl der Rohsignale, blockierte Einstiege und Abschlüsse.
- [Jahresbeiträge](annual.csv) verwenden das UTC-Einstiegsjahr auf dem durchlaufenden Konto. 2026 endet am 20. Dezember. ENA beginnt am 1. Oktober 2025, alle übrigen am 1. Januar 2024.
- `no3` und `no5w` entfernen getrennt die drei größten positiven Abschlüsse bzw. fünf besten positiven ISO-Einstiegswochen der jeweiligen Auswertung. Das Konto wird dabei nicht neu disponiert. Die Jahreswerte dieser beiden Spalten sind daher nicht addierbar.

## Daten und Reproduktion

[Prüfsummen und Abdeckung](panels.csv) dokumentieren die verwendeten OKX- und Binance-Reihen. Für die vier neuen Märkte stammen die letzten 60 Tage aus dem [M19-Artefakt](../../m19/README.md) 17409008188. Die früheren Viertelstunden stammen aus der öffentlichen OKX-Historie. Die monatlichen OKX-Fundingarchive überschneiden sich an 119 Terminen pro Markt mit dem Artefakt. Der Abgleich erfordert identische Raten. Späte Buchungen werden wie in M19.24 der nominalen Abrechnungsstunde zugeordnet. Dies kann Ausführungen genau am Termin beeinflussen. Binance Vision liefert die Spot- und Futures-Kerzen mit SHA-256-Prüfsummen. Kein fehlender Wert wird interpoliert.

Aus diesem Verzeichnis mit Python, NumPy und curl vor dem Jahreswechsel in Wien ausführen. Die [Kontrolldaten](../../m193/README.md) müssen unter `/tmp/m193` und das originale ZIP unter `/tmp/m19.zip` liegen. Das Skript prüft die Kontrollkonten gegen die früheren Abschlüsse, Nettowerte, Rückgänge und beide Stresstests.

```sh
python -B -m unittest -q
python -B acquire.py /tmp/m195transfer
python -B compute.py /tmp/m195transfer /tmp/m193 /tmp/m19.zip /tmp/m195transfer/out
for f in panels outcomes annual; do cmp "$f.csv" "/tmp/m195transfer/out/$f.csv" || exit 1; done
```
