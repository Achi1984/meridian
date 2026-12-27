# RE62 und RE63 · Edelmetalle und monatlicher Marktwechsel

**Keine Freigabe.** Beide Edelmetallregeln bleiben nach Kosten hinter Halten. Die Rotation hat im Rückblick den höheren Endwert, aber über 60 % Rückgang in beiden Fenstern und eine ausgeprägte Abhängigkeit von einzelnen Bitcoin-Gewinnen.

Je 1.000 USD Anfangskapital mit Wiederanlage. USD-Ergebnis nach Basiskosten, maximaler Rückgang aus Schlusswerten an US-Handelstagen. Früh 02.01.2015 bis 31.12.2019. Spät ab 02.01.2020 bis 30.11.2026 für Edelmetalle und bis 22.05.2026 für das gemeinsame Universum mit BTC. Alle Perioden beginnen mit frischem Kapital und vorlaufender Signalhistorie. Die Haltekontrollen starten bei RE62 zur ersten Eröffnung, bei RE63 zum ersten Schluss je Markt. Sie werden zum jeweils letzten Schluss liquidiert.

| Regel | Früh netto | Spät netto | Spät max. Rückgang | Spät netto ohne fünf beste Abschlüsse |
|---|---:|---:|---:|---:|
| GLD, SMA200 | +166,31 | +900,29 | 30,36 % | −282,70 |
| GLD halten | +268,78 | +1.306,30 | 34,89 % | keine Aussage |
| SLV, SMA200 | −123,63 | +912,57 | 48,09 % | −704,84 |
| SLV halten | +113,56 | +1.301,50 | 65,11 % | keine Aussage |
| Rotation | +11.800,09 | +4.994,99 | 60,56 % | −1.974,12 |
| Viermal 25 % halten | +5.943,22 | +3.916,55 | 59,23 % | keine Aussage |

## RE62

Jeweils vollständiger Kauf von GLD oder SLV bei Schluss über dem einfachen Mittel der letzten 200 Sitzungen einschließlich dieses Schlusses. Sonst unverzinstes USD-Guthaben. Ausführung zur folgenden bereinigten Eröffnung (Open × Adj Close / Close). Ein noch offener Bestand wird am letzten Schluss liquidiert. Am letzten Handelstag wird keine Position mehr eröffnet. Zwei getrennte Konten. Im späteren Test verringerte die Regel bei Silber den maximalen Rückgang um 17,02 Prozentpunkte. Im frühen Test stieg das Risiko gegenüber Halten.

## RE63

An jedem Monatsende zählt die Rendite über 126 US-Sitzungen in QQQ, SPY, GLD und BTC. Die stärkste positive Rendite erhält das gesamte Konto. Bei keinem positiven Wert bleibt das Konto in USD. Der Wechsel erfolgt am zweiten folgenden US-Handelstag zum jeweiligen Schluss. Der Tagesschluss von BTC liegt später als der US-Schluss. Beim Wechsel aus BTC in ein Wertpapier wird deshalb erst am darauffolgenden US-Schluss gekauft. Keine Doppelbelegung. Die Kontrolle kauft je 250 USD nominelles Budget inklusive Kosten und schichtet nicht um.

Im frühen Test brachte ein einziger BTC-Abschluss im Juni 2018 bereits +15.372,55 USD bei insgesamt neun abgeschlossenen Positionen. Im späteren Test entfielen +4.608,40 USD von +4.994,99 USD auf sieben BTC-Positionen bei 21 Abschlüssen insgesamt. Bei doppelten Kosten verbleiben spät +4.833,44 USD, ohne die fünf besten positiven Ausstiegswochen bei normalen Kosten −1.974,12 USD. Für die Konzentrationsprüfung werden Beiträge in unveränderter Höhe entfernt. Ein Verlust über 1.000 USD nach dieser Entfernung stellt keinen nachsimulierten Kontoverlauf dar.

## Daten, Kosten und Grenzen

Bereinigte Schlusskurse der US-Produkte aus dem gemeinsamen RE56-Archiv und [Coin Metrics PriceUSD](https://github.com/coinmetrics/data/blob/f1a36afb962731c387bb03982758ab0103063da5/csv/btc.csv). Der letzte vollständige BTC-Tag im eingefrorenen Archiv ist der 23.05.2026, ein Samstag. Bewertet wird nur an US-Sitzungen. Wochenend- und Intraday-Verluste können daher größer sein. Das Universum besteht aus heute bekannten Instrumenten. Es ist keine historische Prüfung der tatsächlichen europäischen Handelbarkeit.

Pro Kauf und Verkauf von ETF- bzw. Metallprodukten 3 Basispunkte plus 0,35 USD, bei BTC 10 Basispunkte. Unter Stress verdoppeln sich beide Kostenbestandteile. Modellierte Bruchstücke, keine Hebel oder Short-Positionen. Kein Funding, keine Währungsumrechnung, Steuer oder gesonderten Transferkosten. Freie Mittel nach dem Verkauf stehen im Modell zeitnah bereit. Abwicklungsfristen oder Transfers zwischen Börsen können länger dauern. Bereinigte Kurse und der BTC-Referenzpreis sind Näherungen, keine bestätigten Ausführungen.

[Kontowerte](rot_scores.csv) · [Abschlüsse nach Ausstiegsmonat](rot_trades.csv) · [Ranglistendaten](rot_summary.csv). Nach Bereitstellung von prices.parquet im Verzeichnis research/re5665 mit python rotation.py und python -m unittest -q rot_test reproduzierbar. Die BTC-Datei wird beim ersten Lauf geladen und per SHA-256 geprüft. Vier Tests prüfen Kosten, Signalverzögerung, zeitliche Stabilität und alle Journal- und Wochensummen.
