# TS42–50 · Wie stabil ist der Vorsprung?

Stand 31.12.2026 · [Prüfplan #3265](https://github.com/Achi1984/meridian/issues/3265) · [TS41](../ts41/README.md) · Keine Freigabe. Die Ergebnisse von 2024 waren vor dieser Prüfung bereits bekannt. Alle Diagnosen nutzen dieselben 53 Wochen mit den mittleren modellierten Abrechnungspreisen. Keine neue Marktstudie oder Parameterwahl.

## TS50 · Vergleich auf identischen Wochen

| Rang nach wöchentlicher Sharpe | Sharpe | Ende aus 1.000 USD | Max. Wochenrückgang | Stress | Ohne fünf beste Wochen |
|---|---:|---:|---:|---:|---:|
| 1 · Residual Momentum | 0,1433 | 1.637,80 | −47,96 % | 1.321,55 | 630,96 |
| 2 · Rohmomentum | 0,0797 | 1.183,31 | −65,64 % | 938,65 | 478,94 |

Beide scheitern an der Gewinnkonzentration. Bei Residual Momentum schließt auch das gepaarte 95-Prozent-Intervall der wöchentlichen Differenz aus TS41 null ein. Weitere Meridian-Strategien erhalten ohne vergleichbare Netto-Wochenwerte keinen Rang. Keine automatische Übernahme in die App.

## TS42–44 · Was durch Auswahl erklärbar bleibt

Die [Inventur](register.json) übernimmt 20 historische Versuchsbelege aus docs/strategy-lab/historical-trial-ledger-20261015.json am Stand 0530aeaad859ae3c219e273d9541d68688958142. Die zwölf dortigen Ergebnisbelege gehören zu dieser Historie und werden nicht dazugezählt. Das separate trial-register.json enthält dort keine weiteren Versuche. TS41 zählt als eine Hypothese mit Kontrolle, kein neuer Versuch je Kostenrechnung. Fehlende ältere Varianten und Abhängigkeiten bleiben unbekannt. Die [Copilot-Inventur](https://github.com/Achi1984/meridian/pull/3268) wird getrennt geführt.

TS43 hält die ausgewählten vier Symbole je Woche fest. PCG64 mit Seed 3243 verteilt in 10.000 Pfaden jede Woche unabhängig zwei Long- und zwei Short-Richtungen gleichverteilt über sechs Möglichkeiten. Der nicht handelbare BLZ-Platz bleibt nach Verteilung leer. Funding wechselt mit der Richtung, Umsatzkosten bleiben bestehen. Die mittlere Indexabrechnung, Wiederanlage und 1.000 USD Startwert gelten für alle. 1.082 Pfade erreichen mindestens den beobachteten Endwert. 6.827 enden im Verlust. Median 718,75 USD, 5. und 95. Perzentil 238,63 und 2.109,71 USD. Das misst nur die Richtungszuweisung unter dieser Zufallsannahme. Die Auswahl der Coins, frühere Suchen und zeitliche Abhängigkeiten werden dadurch nicht neutralisiert.

TS44 verwendet die [Deflated Sharpe Ratio](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf) als Sensitivität. Sharpe pro Woche mit Stichprobenstandardabweichung und Nullzins, empirische Schiefe und nicht exzessbereinigte Kurtosis, Streuung der zwei Wochen-Sharpes 0,0450. Für 2, 10, 100 und 1.000 hypothetische unabhängige Versuche ergeben sich 0,818, 0,708, 0,588 und 0,491 für Residual Momentum. Sehr kleine Modellstichprobe, unsichere Streuung und keine Korrektur serieller Abhängigkeit. Keine belastbare projektweite DSR.

## TS45–47 · Stabilität

Acht aufeinanderfolgende Blöcke mit 7,7,7,7,7,6,6,6 Wochen bilden 70 Aufteilungen in je vier Blöcke zur Auswahl und vier zur Kontrolle. 48-mal wechselt die Führung. Von 46 Teilungen mit Residual Momentum vorn verliert es 24 auf der Gegenseite. Die komplementären Teilungen kommen in beiden Richtungen vor. Bei zwei Modellen ist die Rangumkehr eine deskriptive CSCV-Diagnose. Eine allgemeine Überoptimierungswahrscheinlichkeit bleibt offen. Kein zeitlich unabhängiger Vorwärtstest.

Je Konto werden für TS46 die fünf höchsten Nettowochen durch Cash ersetzt. TS47 zeigt in segments.csv vier aufeinanderfolgende Abschnitte mit 14,13,13,13 Wochen. Residual Momentum führt in drei davon, hat aber nur in zwei eine positive Sharpe.

## TS48–49 · Unabhängige Prüfung und Reproduktion

Die [Claude-Referenz](https://github.com/Achi1984/meridian/issues/3266) aus Lauf 52919331218 nutzte die übergebenen Werte. Alle 106 Eingaben wurden lokal exakt gegen weeks.csv geprüft. Die unabhängige Rechnung bestätigt Sharpe, Endkapital, Ergebnis ohne fünf beste Wochen und 48 Rangwechsel. Keine unabhängige Prüfung der Marktdaten.

Im Modulverzeichnis mit Python, NumPy 2.3.5 und pandas 2.2.3 erst `python -m unittest -v`, dann `python review.py`. Letzteres prüft die Eingabe-Prüfsummen und schreibt die vier abgeleiteten Berichte neu.

TS48 beginnt mit dem Signal am 04.01.2027, Einstieg 05.01., erste vollständige Woche am 12.01. UTC. Der Offline-Import `python forward.py wochen.csv 2027-01-12T00:00:00Z` erwartet entry,rules,residual,raw mit Dienstag 00 UTC als YYYY-MM-DDT00:00:00Z, TS41-Commit als Regelnachweis und zwei geprüften dezimalen Nettorenditen. Der Import prüft Vollständigkeit und Regelkennung. Eine unabhängige Prüfung der tatsächlichen Ausführung bleibt erforderlich. Keine Daten vor Auswahl, keine offenen Wochen, kein automatischer Start. Stand heute null abgeschlossene Vorwärtswochen.
