# RE56–65 · Nasdaq 100 und S&P 500 im Vergleich

**Keine neue Handelsfreigabe.** Halten erzielte in beiden Zeiträumen bei beiden Indizes die höchste Nettorendite unter den jeweils zugehörigen Tagesregeln. Der S&P-500-Ausbruch verringerte die zwischenzeitlichen Verluste am stärksten unter den voll investierenden S&P-Regeln. Im frühen Zeitraum fehlen ihm bei doppelten Kosten ohne die fünf besten Trades 2,13 USD zum Kapitalerhalt.

[Vorabplan](PLAN.md) im Commit 520df4e zu #2803 · [Ranglisten](ranking.csv) · [196 Auswertungen](results.csv) · [Kosten](costs.csv) · [Reproduktion](verify.sh)

## RE56 · Datenbasis und Aussagekraft

Jedes Konto startet getrennt mit 1.000 USD am 02.01.2015 bzw. 02.01.2020. Ende 31.12.2019 bzw. 30.11.2026 mit gesondert bezeichneten kürzeren Fenstern. Bruchteile, Wiederanlage, unverzinstes Restguthaben, keine Hebel oder Leerverkäufe. Tageswerte ab 2013 zum Vorlauf. Historische Renditen nach modellierten Handelskosten, vor individuellen Steuern. Keine unabhängige Bestätigung aus künftigen Daten.

[Archiv Dezember 2026](https://github.com/Johnbrick123/sp500-data/releases/tag/snapshot-2026-12) mit fester Prüfsumme in [fetch.py](fetch.py). Das Drittarchiv kombiniert verschiedene Datenlieferanten. Historische S&P-Mitglieder ab jeweils letzter verfügbarer Zusammensetzung, keine Rückübertragung der heutigen Liste. Für Schlussrenditen adj_close, für die zugehörige Eröffnung open × adj_close / close. Der ETF QQQ bildet hier den Nasdaq 100 ab, SPY den S&P 500. Das sind US-Preisreihen, keine Ausführungen eines österreichischen Depots. Keine Kosten für FX im Basismodell, keine echte Bruchstückausführung nachgewiesen.

## RE57–58 · Tagesstrategien

Signal nach Schluss, Kauf oder Verkauf zur nächsten Eröffnung. Die Position bleibt bei unverändertem Zustand bestehen. Bestehende Signale werden am ersten Testtag berücksichtigt. Verkauf am letzten Schluss falls noch investiert. Prozentwerte je Zeitraum kumuliert. Maximaler Rückgang aus Schlusswerten, nicht intraday. [Kontodetails](indices.csv) · [Journal](index_trades.csv)

| Konto | 2015–19 netto | Rückgang | 2020–Nov. 2026 netto | Rückgang |
|---|---:|---:|---:|---:|
| QQQ halten | +114,54 % | 22,79 % | +218,82 % | 35,12 % |
| QQQ Trend | +35,24 % | 26,68 % | +176,34 % | 23,27 % |
| QQQ Trend mit Marktbreite | +35,06 % | 28,64 % | +80,55 % | 24,08 % |
| QQQ Ausbruch | +17,16 % | 13,76 % | +93,21 % | 19,70 % |
| SPY halten | +71,95 % | 19,34 % | +149,01 % | 33,70 % |
| SPY Trend | +35,03 % | 14,27 % | +87,86 % | 19,66 % |
| SPY Trend mit Marktbreite | +35,94 % | 14,73 % | +59,17 % | 23,48 % |
| SPY Ausbruch | +32,03 % | 9,06 % | +80,08 % | 8,43 % |

Trend bedeutet Schluss über dem einfachen 200-Tage-Mittel einschließlich des Signaltags. Ausbruch bedeutet Kauf über dem höchsten der 20 vorherigen Schlüsse und Verkauf unter dem niedrigsten der 10 vorherigen Schlüsse. [Marktbreite](breadth.csv) verlangt zusätzlich zum Trend mindestens die Hälfte der auswertbaren S&P-Mitglieder über der eigenen 200-Tage-Linie. An allen 2.995 Testtagen waren mindestens 98,41 % auswertbar. Der Filter verlor im späteren Zeitraum bei beiden Indizes Rendite und erhöhte den Rückgang.

Beim SPY-Ausbruch verblieben bei normalen Kosten ohne die besten fünf Abschlüsse +33,34 bzw. +176,97 USD. Bei doppelten Kosten allein +270,72 bzw. +715,05 USD, kombiniert mit der Entfernung −2,13 bzw. +121,12 USD. Für die Konzentrationsprüfung werden positive USD-Beiträge separat je Trade und je ISO-Ausstiegswoche entfernt. Das verändert die spätere Positionsgröße nicht. Bei einer einzigen Halteposition ist diese Diagnose nicht sinnvoll.

## RE59 · Eröffnung

[Abdeckung](sessions.csv) anhand der [Fünfminutendaten aus #2802](../re5155/README.md). US-Ortszeit angenommen. Nur vollständige reguläre Tage mit vollständigem Vortag laut US-Sitzungsfolge. Der letzte Fünfminutenschluss ist ein Näherungswert für die Schlussauktion. Der Vollständigkeitsfilter ist eine nachträgliche Datenkontrolle. Er wäre beim Einstieg noch nicht vollständig bekannt. Verkürzte Tage und Tage nach fehlenden Sitzungen werden ausgeschlossen.

Kauf 10:15 bei positiver erster halber Stunde, Verkauf 15:45. Mit zusätzlicher positiver Eröffnungslücke QQQ −253,71 / −9,16 USD, SPY −356,77 / −173,87 USD. Kontrollregel ohne Lücke noch schwächer. QQQ endet 03.10.2024, SPY 30.04.2024. Die hohen fixen Kosten bei vielen Orders verbrauchen in drei Stressläufen der Kontrolle fast das gesamte Kapital. Falls die zwei Mindestgebühren schon nicht mehr gedeckt sind, endet der Handel. Die Ausstiegswerte erfassen keine untertägigen Verlustspitzen.

## RE60–63 · Andere Handelsideen

- [Aktienmomentum](stocks.csv). Monatlich fünf damalige S&P-Mitglieder mit der stärksten positiven 126-Sitzungs-Rendite. Je ein Fünftel, vollständiger Verkauf vor Neuanlage, bei Austritt kein Nachrücker bis zur nächsten Runde. +56,50 und +3.866,06 USD. Die spätere Rechnung kippt ohne die fünf besten Verkaufswochen auf −1.127,51 USD. Der letzte Betrag beschreibt eine Beitragsrechnung, keinen negativen Kontostand. Bei doppelten Kosten früh −214,10 USD. [Übernahmefälle](actions.md) · [Journal](stock_trades.csv)
- [Quartalsmeldungen](earn.md). 288 SEC-Ereignisse bei sechs heute bekannten Aktien. Nach positiver Erstreaktion −7,35 und +112,79 USD. Im späteren Test mit doppelten Kosten ohne die fünf besten Wochen −41,70 USD. Keine repräsentative Stichprobe aller Aktien.
- [Gold und Silber](rot.md). Die 200-Tage-Regel liegt bei beiden in beiden Zeitfenstern unter Halten.
- [Rotation](rot_scores.csv). Monatlich stärkstes positives 126-Tage-Momentum aus QQQ, SPY, GLD und BTC. Spät bis 22.05.2026 +4.994,99 USD, davon +4.608,40 USD aus BTC, bei 60,56 % maximalem Rückgang. Früh nur neun Verkäufe und 71,13 % Rückgang. Ohne die fünf besten Abschlüsse jeweils negativ. Die Schlussbewertung an US-Handelstagen unterschätzt mögliche BTC-Verluste am Wochenende.

## RE64 · Kostenprüfung

[Kosten je vollständigem Kauf und Verkauf](costs.csv). 1 bp entspricht 0,01 %. Die Basiskalkulation enthält 3 bp je Seite für Spread und Slippage plus 0,35 USD pro Order, bei Einzelaktien 5 bp plus 0,35 USD. Stress verdoppelt beides. Für einen ETF-Auftrag über 1.000 USD ergeben sich bei unverändertem Mittelkurs insgesamt 1,30 USD bzw. 2,60 USD. Bei 166,67 USD entsprechen bereits 0,80 USD rund 48 bp für beide Seiten. Kein pauschales Abrechnen beider Seiten am Einstieg. Die Simulation verwendet das jeweilige tatsächliche Nominal und reserviert Kaufkosten. BTC in der Rotation 10 bzw. 20 bp je Seite.

Der [US-Tarif von IBKR](https://www.interactivebrokers.ie/en/pricing/commissions-stocks.php?re=amer) dient als Referenz für das Mindestentgelt, keine Rekonstruktion historischer Rechnungen. Fremdgebühren, Aktienzahlstaffeln, Mindeststückelung und Spread zu jedem Orderzeitpunkt sind nicht belegt. Für [europäische Orders](https://www.interactivebrokers.ie/en/pricing/commissions-stocks.php?region=europe) zeigt die Kostentabelle separat die Annahme 0,05 %, mindestens 1,25 EUR, plus 3 bp je Seite. [Trading 212 Invest](https://helpcentre.trading212.com/hc/en-us/articles/11471996799517-What-are-the-fees-in-the-Invest-ISAs-and-SIPP) nennt 0,15 % für Umrechnung und keine Invest-Provision. Die [API](https://docs.trading212.com/api/section/general-information/api-limitations) rechnet in der Hauptwährung ab. floor simuliert 1 bp ohne Fixum, fx simuliert 18 bp je Seite mit wiederholtem Währungswechsel. Für SPY-Ausbruch spät reichen die Ergebnisse von +623,74 USD bei fx bis +872,98 USD bei floor. Keine gemessenen EUR-ETF-Ausführungen. Der [Vergleich von SXR8 und SXRV](../re5155/stocks.md) bleibt separat.

## RE65 · Auswertung und Audit

29 Modelle einschließlich Kontrollen, getrennte Ranglisten für Tagesregeln, Risikomodelle, kürzere Intraday-Historien und Rotation. Sortiert nach dem schlechteren Fenster unter Kostenstress und danach geringerem maximalem Rückgang. Keine annualisierten Renditen. Für Aktien und Quartalsmeldung dient SPY halten als Referenz. Die Kontrollkonten selbst erhalten keine Freigabe. Mit gleichem Kapital besteht weiterhin unterschiedliches Risiko.

Die zusätzliche Variante vol setzt den Anteil beim Einstieg auf 10 % geteilt durch die annualisierte Standardabweichung der vorherigen 20 Tagesrenditen, maximal 100 %. Sie passt offene Positionen nicht laufend an. Auch bei Halten erfolgt nur eine anfängliche Größenfestlegung. Die tatsächlich realisierte Volatilität ist damit nicht automatisch gleich. SPY-Ausbruch vol erzielt +23,85 und +35,34 % bei maximal 7,42 bzw. 7,31 % Rückgang. Im frühen kombinierten Stresstest −3,02 USD.

[Claude #2804](https://github.com/Achi1984/meridian/actions/runs/52070970950) lieferte ref57.py und test_ref57.py. Alle drei Signale auf 6.998 Tageszeilen inklusive Vorlauf stimmen überein. [Copilot #2806](https://github.com/Achi1984/meridian/pull/2806) lieferte session_gaps.py und test_session_gaps.py am Stand a7f5038. Unabhängige Sitzungsprüfung auf derselben Kalender- und Preisbasis für 2.408 QQQ- und 2.281 SPY-Sitzungen ohne Abweichung. Keine unabhängige Bestätigung der Quelldaten. Insgesamt 33 grüne Tests. Zehn zentrale Tabellen im zweiten Abruf aus dem lokalen Cache bytegleich.

### Nachrechnen

Im Verzeichnis research/re5665 mit Python 3.12, pandas, NumPy, pyarrow und curl den Befehl `sh verify.sh` ausführen. Die Fremdarchive werden anhand fester Quellen und Prüfsummen geladen. Die vorhandene RE51–55-Implementierung im benachbarten Verzeichnis ist erforderlich. Das SEC-Register ist enthalten. Kein Zugriff auf Produktionsdatenbanken, Konten oder Broker. Keine automatische Aktivierung.
