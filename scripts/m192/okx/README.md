# M19.11 · ETH und ENA auf OKX

Je Markt 35.040 bestätigte Viertelstunden vom 21.12.2025 00:00 bis zum 20.12.2026 23:45 UTC. Die Volumenreihe zählt Kontrakte. Beim Abgleich mit dem Archiv aus MQ15 stimmten je Markt alle 5.760 Kerzen und 180 Fundingbuchungen des überlappenden Zeitraums überein.

| USDT-Swap | Fundingbuchungen | Beobachteter Abstand |
|---|---:|---|
| ETH | 1.095 | durchgehend acht Stunden |
| ENA | 1.972 | vier Stunden bis 09.10.2026 08:00 UTC, danach acht Stunden |

Das [OKX-Monatsarchiv](https://www.okx.com/historical-data) enthält die einzelnen Abrechnungen. Im [Oktober-Archiv von ENA](https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/202610/ENA-USDT-SWAP-fundingrates-2026-10.zip?v=1001) wechselt die Frequenz. Ein konstantes Achtstundenraster würde 877 Buchungen unterschlagen. Die letzte Monatsdatei November endet am 30.11. um 08:00 UTC. Der API-Abruf von 100 realisierten Fundingwerten ergänzt die Reihe bis einschließlich 20.12. 16:00 UTC. Je Markt sind die 39 überlappenden Werte identisch. Keine fehlenden Raten ergänzt oder interpoliert.

## Reproduktion

Mit Python 3.12 und curl vor dem Jahreswechsel in Wien aus diesem Verzeichnis starten. Lokaler Cache und Ausgaben bleiben außerhalb des Git-Verzeichnisses.

```sh
python download.py /tmp/m192 /tmp/m19.zip
```

Der zweite Pfad verweist auf das unveränderte GitHub-Actions-Artefakt 17409008188. Das Skript ruft pro Markt 117 Seiten historischer Kerzen, zwölf Monatsarchive und eine Seite Fundingdaten ab. Die Prüfung umfasst Zeitraster, Werte, Überschneidungen und SHA-256 der Ausgabedateien. Die API-Verfügbarkeit wandert mit der Zeit. Die Reproduktion aus dem lokalen Cache wurde geprüft. Keine Aussage über die Ausführbarkeit der modellierten Kurse.
