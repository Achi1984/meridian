# M20.136–140 · Isolierter Short

**Verwerfen.** Gegenüber 20 % unverzinstem Cash verbessert der Short das frühe Fenster. Nach Abzug der fünf besten Wochen bleibt das kombinierte Ergebnis dort negativ. Im späteren Fenster verschlechtert der Short sowohl Netto als auch Drawdown gegenüber Cash. Keine Aktivierung.

| Fenster UTC | bp je Seite | Defensiv netto | 80/20 Cash netto | 80/20 Short netto | davon Short | Short-Mix ohne Top 5 | Short-Mix DD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Binance 29.01.22–31.12.23 | 7 | 69,96 | 55,97 | 82,51 | +26,55 | −89,35 | 6,94 % |
| Binance 29.01.22–31.12.23 | 14 | 33,44 | 26,75 | 48,51 | +21,76 | −114,47 | 8,01 % |
| OKX 29.01.24–30.11.26 | 7 | 799,75 | 639,80 | 605,63 | −34,17 | 221,11 | 7,78 % |
| OKX 29.01.24–30.11.26 | 14 | 732,20 | 585,76 | 544,49 | −41,27 | 171,53 | 8,44 % |

136–137. Je 1.000 USDT Startkapital. Vier SHA-256-geprüfte defensive Handelslisten aus M20.101 bilden die Referenz. Für beide Mischungen skalieren alle defensiven Teilpositionen linear mit 0,8. Keine neue Losrundung oder Prüfung von Mindestgrößen. Getrennte Konten ohne Umschichtung.

138. Das zweite Konto hält 200 USDT Cash oder handelt nach short195 mit 17 bzw. 31 vollständig im Fenster liegenden 24-Stunden-Shorts. Pro Einstieg höchstens 200 USDT oder das kleinere verfügbare Guthaben inklusive Einstiegsgebühr. Jeder Ausstieg wird gegen die ursprüngliche Rendite geprüft. Funding wird mit umgekehrtem Vorzeichen verbucht, Kosten bleiben auf beiden Seiten positiv.

139. Gemeinsame Bewertung offener Positionen zu 15-Minuten-Eröffnungskursen inklusive hypothetischer Ausstiegskosten und bisherigem Funding. Exakte Verkäufe zwischen Rasterpunkten fließen ab dem nächsten Rasterpunkt ein. Im frühen Fenster fehlt je ein gemeinsamer Bewertungspunkt bei Defensiv und Cash, beim Short-Mix fehlen zwei. Diese Zeitpunkte entfallen ohne Kursfortschreibung. DD gilt für beobachtete Punkte. OKX ist vollständig. Der Stressabzug verwendet die fünf höchsten positiven summierten UTC-ISO-Wochenergebnisse beider Konten nach Verkaufszeit, ohne erneute Positionsberechnung.

140. Der beobachtete DD bleibt unter 15 %. Die Bedingungen für positives Stressnetto und Mehrertrag in allen vier Fällen sind verfehlt. Keine Parametervariation.

Offline mit den bisherigen Modulen risk51, phases185, short195 und ihren Abhängigkeiten im PYTHONPATH ausführen. Erstes Argument ist das Marktarchiv, zweites der Ordner mit den vier defensiven CSVs.

```sh
python short136.py /tmp /tmp/m20101 > short136.csv
python -m unittest test_short136
```
