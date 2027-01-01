# Gleichlauf und Vorlauf von Aktien, Krypto und Gold

[Vorabfestlegung](https://github.com/Achi1984/meridian/issues/2272#issuecomment-7963495639) · [Alle Ergebnisse](factors.csv)

In 140 US-Sitzungen 2022–2025 mit SPY-Verlusten ab 1 % verlor SPY im Mittel 1,78 %, BTC 2,33 %, ETH 3,52 % und GLD 0,05 %. BTC fiel in 53,57 % dieser Intervalle stärker als SPY, ETH in 62,86 %. Ein ETH-Short ab dem nächsten gemeinsamen Handelstag hätte nach Modellkosten im Mittel 83,33 Basispunkte verloren. Der schlechteste solche Handel verlor 18,70 % des Nominals. In beiden Fenstern lag jede der 16 Richtungen schon bei einfachen Kosten im Mittel pro Trade unter null, jeweils auch long und short getrennt.

## Leseschlüssel

- SPY und QQQ stehen für US-Aktienindizes. GLD steht nur für Gold. Die Kursreihen aus #2268 sind bekannte historische Daten.
- n beschreibt Schlussrenditen auf dem US-Handelskalender. Montag gegenüber Freitag umfasst auch das Krypto-Wochenende. Krypto-Schluss UTC ist später als der US-Börsenschluss desselben Datums. Die Intervalle überlappen und zeigen keine Kausalität.
- r ist die Pearson-Korrelation, beta die OLS-Steigung mit Konstante. down beschränkt auf negative Quellrenditen. shock beschränkt auf Quellrenditen ≤ −1 %. falls_more_pct gibt den Anteil dieser Fälle mit noch negativerer Zielrendite an.
- next_beta misst den Zusammenhang der Quellrendite mit der Rendite vom nächsten US-Handelstag zur Eröffnung bis zu dessen Schluss im Zielmarkt. Für Krypto gilt der volle UTC-Tag dieses Datums. Jedes Fenster beginnt neu. next_n schließt den letzten Quelltag aus.
- long bei Quelle ≥ +1 %, short bei ≤ −1 %, all umfasst beide. n zählt Trades, 1 und 2 stehen für einfache und doppelte Kosten. bp ist der arithmetische Netto-Mittelwert in Basispunkten des Nominals, win_pct der Anteil positiver Trades, worst_bp der schlechteste Trade. Keine Aufzinsung. Gebühr, halber Spread und Slippage zusammen 25 bp pro Kryptoseite und 10 bp pro ETF-Seite auf den jeweiligen Eintritts- und Austrittswert. Zusätzlich 3 bp Pauschale pro Short. Keine historischen Leih- oder Fundingreihen, keine Prüfung der Ausleihbarkeit und keine Hebel- oder Liquidationssimulation.
- p testet einseitig den mittleren Tagesgewinn der kombinierten Regel bei doppelten Kosten einschließlich handelsfreier Tage auf dem US-Kalender. Bartlett-Lags 1–5, Normalapproximation, p_holm über 16 Richtungen je Fenster. passes_window verlangt korrigiertes p ≤ 0,05, mindestens 30 Trades je Seite sowie positiven Mittelwert je Seite unter Stress. passes_both verlangt zwei bestandene Fenster.
