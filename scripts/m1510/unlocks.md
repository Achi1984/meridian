# M15.09 · Welche Angebotsänderung war vor dem Signal bekannt?

**Ein konkreter Freigabetermin liegt im Binance-Fenster von SUI.** Bei BABY und APT waren laufende Staking-Emissionen bekannt. Für diese beiden Beispiele liefern die vorab verfügbaren Angaben keinen belastbaren einzelnen Freigabetag im Fenster. Die drei ausgewählten Fälle haben einen bestätigten OKX-Start vor dem Signal. Eine Häufigkeit für das gesamte Universum lässt sich daraus nicht schätzen.

## Zuordnung nach Handelsuhr

Zeitpunkte aus [calendar.csv](calendar.csv). Alle Angaben in UTC, Start 00 Uhr einschließlich, Ende nach 120 Stunden ausschließlich. Der tatsächliche Stopp kann die Position früher schließen. Die Prüfung bezieht sich auf das geplante Fenster.

| Kontrakt | Binance-Signal auf OKX | OKX-eigener Tag 30 | Vorher bekanntes Angebot |
|---|---|---|---|
| SUI | 02.–07.06.2023 | 04.–09.06.2023 | Für 03.06.2023 angekündigte Freigabe von 61 Mio. SUI. Nur das frühere Signal erfasst diesen Termin. |
| BABY | 05.–10.05.2025 | 10.–15.05.2025 | Anfängliche jährliche Inflation von 8 % für Staking-Prämien. Beide Fenster unterliegen demselben veröffentlichten Modell. |
| APT | 18.–23.11.2022 | 18.–23.11.2022 | Staking-Prämien je Epoche mit anfänglichem Höchstsatz von 7 % jährlich. Kein planmäßiger Investor- oder Kernteam-Unlock in den ersten zwölf Monaten. |

## Quellen und Grenzen

- **SUI.** [The Block vom 30.05.2023](https://www.theblock.co/news/ecosystems/2023-05-30-optimism-sui-set-for-large-token-unlocks-worth-a-combined-650-million-232511) meldete den geplanten Termin vor beiden Einstiegen. Es handelt sich um denselben Fall wie in [M15.04](../m1505/unlocks.md). Er zählt nur einmal, auch wenn zwei Börsen den Kontrakt anbieten.
- **BABY.** [Kraken, Crypto Asset Statement vom 11.04.2025](https://assets-cms.kraken.com/files/51n36hrp/facade/ef073111333db7b60ac41377aac07f6de36c51d8.pdf) und die [archivierte Babylon-Dokumentation](https://resources.cryptocompare.com/asset-management/19241/1744019396444.pdf) nennen 10 Mrd. BABY Anfangsmenge und jeweils vier Prozentpunkte für Bitcoin- und BABY-Staker. Rechnerisch ergeben sich bei konstantem Anfangsbestand und linearer Verteilung rund 10,96 Mio. BABY in fünf Tagen (10 Mrd. × 0,08 × 5 / 365). Das ist eine Größenordnung. Die tatsächlich erzeugte, frei verfügbare oder verkaufte Menge ist unbekannt.
- **APT.** [Aptos Foundation vom 17.10.2022](https://aptosnetwork.com/currents/aptos-tokenomics-overview) beschreibt die Prämien nach Epochen und separate monatliche Freigaben für Community und Stiftung. Die Monatsangabe allein ordnet keinen Termin dem fünftägigen Fenster zu. Für die Sperrfrist zählt der Mainnet-Start am 12.10.2022.

**Folgerung.** Die zeitliche Verschiebung bei SUI rechtfertigt eine getrennte Erfassung je Handelsuhr. Sie weist keine Kausalität nach. Die Screening-Regeln bleiben unverändert. Unbekannte Termine bleiben offen. Erst ein vollständiger, zeitgestempelter Kalender könnte eine Auswertung über alle Signale tragen.
