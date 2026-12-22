# Vier Märkte und eine USD-Reserve

[Vorab festgelegter Plan](https://github.com/Achi1984/meridian/issues/2267#issuecomment-7961841965) · [24 Rechnungen](results.csv) · [Gewichte und Transaktionskosten](allocations.csv)

**Ergebnis.** Die dynamische Quote verfehlt die Hürde. 2019–2021 lag sie nach Kosten hinter beiden Kontrollen und verlor vom Hoch mehr als die monatliche Gleichgewichtung. 2022–2025 begrenzte sie den Rückgang auf 19,01 % gegenüber 38,06 % bei monatlichem Ausgleich. Dafür fehlten 1.849,93 USD Nettoertrag je 10.000 USD. Der Vorsprung vor Halten von 223,09 USD schrumpft bei doppelten Kosten auf 30,45 USD. Ohne Verzinsung fällt die dynamische Quote bei einfachen Kosten um 145,22 USD hinter Halten zurück. Keine Betriebsänderung.

## Rechnung

- Je Fenster separat 10.000 USD, kein Kredit. Halten kauft einmal, monthly stellt monatlich je 20 % BTC und ETH Spot, QQQ (Nasdaq-100) und GLD (Gold) wieder her. Rest USD. Dynamic skaliert jeden 20-%-Anteil mit der Stufe aus #2264, auch beim Start. Es gibt keine Garantie für Kapitalerhalt.
- Je zwei nicht überlappende Schlüsse unter 98 % oder über 102 % des SMA200 bewegen die Stufe um 25 Prozentpunkte zwischen 25 und 100 %. Sonst verfällt die Bestätigung. Erstmals verfügbar zum Open t+2, ausgewertet am ersten gemeinsamen Handelstag des Monats. Kein beschleunigter Wiedereinstieg. Historische adjustierte Yahoo-Tageskurse aus [Lauf 51116137425](https://github.com/Achi1984/meridian/actions/runs/51116137425), Start 2019 wegen ETH-Vorlauf. Die Daten waren bereits aus früheren Untersuchungen bekannt.
- Zielbeträge basieren auf dem vorherigen Schlussvermögen plus Zins, vor Kosten. Die Gewichte im Journal sind Zielwerte. Die zeitversetzten Eröffnungen von Krypto und ETFs führen zu Abweichungen. Verkäufe jeweils vor Käufen, sofortige Verfügbarkeit unterstellt. Kein Kauf musste gekürzt werden. Täglicher Drawdown ab Startwert nach Abzug der Verkaufsreserve, ETFs bei Börsenschluss über Wochenenden fortgeschrieben. Intraday-Verluste sind nicht erfasst.
- [FEDFUNDS](https://fred.stlouisfed.org/series/FEDFUNDS) der Federal Reserve, Monatsdurchschnitt in Prozent p.a., jeweils zwei Kalendermonate verzögert. [Monatswerte](rates.json) ab November 2018. Modell für Bargeld, kein zugesicherter Kontozins. Täglich Vortagescash mal max(0, Satz minus 0,50 Prozentpunkte) / 36500. Stress zieht 1,00 Prozentpunkt ab. interest_usd sind direkte Gutschriften. Der Unterschied zum zinslosen Lauf enthält auch die Wiederanlage.
- Handelskosten pro Seite in Basispunkten für Gebühr, halben Spread und Slippage bei Krypto 10/5/10 und ETF 2/4/4. mult 2 verdoppelt alle drei. cost und volume_usd enthalten Erstkauf und Schlussverkauf. cash_pct ist die durchschnittliche tägliche Reserve vor Verkaufsreserve. Fondsaufwand im Kurs. Kein Funding, keine persönlichen Steuern, Währungsumrechnung oder Verwahrkosten.

## Lokal nachrechnen

Mit Python 3.12 aus dem Repository-Stamm in einem Arbeitsverzeichnis ohne gleichnamige Ergebnisdateien ausführen. Das Originalarchiv 17572037400 ist zeitlich begrenzt verfügbar. Die Prüfung erwartet exakt die in portfolio.py festgelegte SHA-256 von inputs.json.

```sh
python3 -m unittest discover -s scripts/reserve -v
python3 scripts/reserve/portfolio.py original.zip
diff -u scripts/reserve/results.csv results.csv
diff -u scripts/reserve/allocations.csv allocations.csv
```
