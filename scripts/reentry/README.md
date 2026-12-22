# Ausstieg und Rückkehr zur vollen Anlagequote

[Auftrag](https://github.com/Achi1984/meridian/issues/2265) · [Festlegung nach Diagnose und vor der einzigen Änderung](https://github.com/Achi1984/meridian/issues/2265#issuecomment-7961310733)

Die Ausgangsregel aus [#2264](https://github.com/Achi1984/meridian/pull/2264) reduzierte in 29 zusammenhängenden Abschnitten die Anlagequote. In jedem der sieben untersuchten Marktfenster lag der größte negative Einzelbeitrag bei 25 % Zielquote. Diese Beobachtung entstand auf denselben historischen Daten, auf denen wir die Änderung geprüft haben. Sie ist kein unabhängiger Nachweis.

## Leseschlüssel

- [events.csv](events.csv) enthält jede Umschichtung der Ausgangsregel. [episodes.csv](episodes.csv) fasst sie je Fenster und Kostenlauf zusammen. Ein Abschnitt beginnt mit der ersten Reduktion und endet bei Rückkehr auf 100 % oder beim letzten Schluss. Ein Teilverkauf beginnt keinen weiteren Abschnitt.
- positive und negative sind Summen der günstigen bzw. ungünstigen Abschnitte nach Kosten, gemessen in USD am Fensterende. negative ist signiert. Zusammen ergeben sie exakt die Differenz zu Halten vor Rundung. Das sind keine realisierten Einzelgewinne. Der entgangene Ertrag erfasst die ganze Untergewichtung, nicht allein die Wartezeit bis zur neuen Order.
- Je Intervall wird freies Cash C bei Startpreis P und nächstem Wechselkurs Q als C × (1/Q − 1/P) in Stücke umgerechnet. Wechselkosten in Stück werden abgezogen. Bewertung zum letzten Schluss abzüglich Verkaufskosten. Bei einem offenen Abschnitt spart das verbleibende Cash zusätzlich die letzte Verkaufsgebühr. Kosten für Erstkauf und Schluss sind im Kontovergleich enthalten. Die Rückkehr selbst kostet auch bei danach leerer Cashposition.
- bear, bull, flat und recovery ordnen denselben Nettovorteil nach dem letzten abgeschlossenen Kurs vor dem Wechsel zu. Schnell erholt bedeutet mindestens 10 % über dem tiefsten Schluss der letzten 20 Sitzungen nach mindestens 10 % Rückgang von einem vorherigen Hoch innerhalb von 60 Sitzungen. Sonst bestimmt das Band von ±2 % um den 200-Tage-Durchschnitt die Phase. Das Etikett gilt für den Intervallbeginn, nicht für jeden Folgetag. Ein Anstieg während eines als Bär gestarteten Intervalls kann deshalb einen negativen Bärenbeitrag erzeugen.
- [recovery.csv](recovery.csv) und [updated_events.csv](updated_events.csv) zeigen die einzige Gegenprobe. Nach zwei Erholungssignalen springt die Quote bei weiter geltender 25-%-Stufe zum Open t+2 auf 50 %. Beim nächsten regulären Zielwechsel gilt wieder die Basisserie. Gleiche Zielquote bedeutet keine zusätzliche Umschichtung. Die Spalten net_change und dd_change vergleichen mit der ursprünglichen Regel in USD und Prozentpunkten. usd und weight sind rückblickende passive Kontrollen mit gleichem mittlerem Dollarbetrag bzw. gleicher mittlerer Quote. NA bedeutet ohne Kredit nicht erreichbar.

## Ergebnis

Keine Verbesserung nach der vorab festgelegten Hürde. Für BTC und QQQ stieg das Netto 2018–2021 und sank 2022–2025. Im zweiten Fenster stieg bei beiden auch der maximale Rückgang. ETH gewann netto bei höherem Rückgang. Bei GLD wurde kein Einstieg vorgezogen. Keine Änderung der laufenden Tests.

Je Anlage 1.000 USD pro Fenster. BTC und ETH Spot in USD, Gold über GLD, Nasdaq-100 über QQQ. ETH fehlt im ersten Fenster wegen zu kurzem Vorlauf. Pro Seite 25 Basispunkte für Krypto und 10 für ETFs inklusive Gebühren, halbem Spread und Slippage. mult 2 verdoppelt diese Annahmen. Kein Hebel oder Cashzins, keine persönlichen Steuern und Verwahrkosten. Rückgang auf Schlusskursbasis einschließlich Verkaufsreserve.

## Reproduktion

Mit steps.py aus Commit 3a18ad17a3a8a79f2bbf14674c502b5ced89aeaf im PYTHONPATH zuerst python -m unittest discover -s scripts/reentry, danach diagnose.py und recovery.py jeweils mit dem unveränderten Archiv regime-research.zip aus Lauf 51116137425 aufrufen. Das Eingabearchiv ist zeitlich begrenzt. Die Skripte prüfen dessen Kursdaten gegen den ursprünglichen SHA-256-Wert. Keine neuen Kurse oder Parameter nachladen.
