# Gemeinsames Konto und Positionsänderungen

Für jeden Lauf starten alle Positionen mit einem gemeinsamen Modellkonto von 1.000 USDT. Das Konto verwendet die Regeln aus #2348 und den verpflichtenden Volatilitätsstopp aus #2352. Gleichzeitige Einstiege werden alphabetisch bearbeitet. Es gelten drei Plätze und eine absolute Korrelationsgrenze von 0,70 auch bei entgegengesetzter Richtung. Das Konto wertet jede Minute aus. Equity enthält offene Gewinne und Verluste nach einer Reserve für Ausstiegskosten. Für die Margin zählt das jeweils offene Bruttonominal ohne Verrechnung gegenläufiger Positionen.

Bei Stoppdistanz d relativ zum Einstieg und Gebührensatz f je Seite beträgt der geplante Verlust je Einheit des Anfangsnominals bei Short d + f × (2 + d), bei Long d + f × (2 − d). Das Modell bucht positive Funding-Zahlungen dem Short gut und zieht sie beim Long ab. Bei einer Teiltransaktion zählt das Funding am Ausführungszeitpunkt noch zur vorherigen Menge. Die Ausstiegsgebühr fällt für die jeweils geschlossene Menge an, beim Wiederaufbau wird eine weitere Einstiegsgebühr berechnet.

## Zeitweise Reduktion

Die Varianten reduce und oi halbieren eine Shortposition höchstens einmal beim ersten ausführbaren Alarm vor regulärem Teilgewinn oder Endausstieg. Die OI-Variante verlangt zusätzlich eine negative OI-Änderung. Fehlende OI-Daten lösen dort keine Reduktion aus. Die Position behält den Platz und das ursprüngliche Risikobudget.

Genau 60 Minuten nach der Reduktion kann die geschlossene Hälfte einmalig zum Open unter dem ursprünglichen Einstieg wieder aufgenommen werden. Der Endausstieg und die reguläre Teilgewinnschwelle müssen noch bevorstehen. Die Ausführung muss das anfängliche Budget bis zum ursprünglichen Stopp einhalten. Bei Reduktions- und Wiederaufbaukursen x und y relativ zum Einstieg und bis dahin aufgelaufenem Funding F je Anfangsnominal gilt deshalb zusätzlich

    0,5 × (y − x) + F ≥ 0,5 × f × (x + y)

Die linke Seite berücksichtigt das Ergebnis der bereits geschlossenen Hälfte und die geänderte Kostenbasis bis zum Stopp. Rechts stehen die beiden zusätzlichen Transaktionskosten. Spätere Fundingzahlungen und Kurssprünge bleiben unbekannt. Die Prüfung kann eine tatsächliche Überschreitung daher nicht ausschließen. Falls der Wiederaufbau entfällt, bleibt die halbe Menge bis zum Endausstieg offen. Nach erfolgreichem Wiederaufbau darf der reguläre Teilgewinn wieder greifen.

## Prüfung und Grenzen

Mit `python -m unittest test_engine` lassen sich im Modulordner sieben synthetische Tests ausführen. Die sechs MP-Kontoläufe aus #2354 wurden auf deren ursprünglicher Tag-60-Stichprobe mit 10 und 20 Basispunkten je Seite für Gesamt-, Früh- und Spätzeitraum reproduziert. Geprüft wurden Anzahl, Netto, maximaler Drawdown, schlechtester Trade, Ergebnis ohne fünf beste Wochen, maximaler Marginbedarf und Anzahl der Budgetüberschreitungen.

Die Simulation setzt vollständige Ausführung zu den modellierten Preisen und funktionsfähige Stopps voraus. Das Konto verwendet Minuten-Opens als Annäherung an die Bewertung und synthetische Marginregeln. Es sendet keine Orders.
