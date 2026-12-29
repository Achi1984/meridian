# Synthetischer Ausführbarkeitsnachweis

Dieses kleine Offline-Modul prüft ausschließlich künstliche Orderbücher. Es
ruft weder Markt-, Konto- noch Holdoutdaten ab und ist nicht mit einem Bot,
Server, Workflow oder einer Handelsfreigabe verbunden. Ergebnisse sind
Rechenbeispiele, keine Aussage über reale Ausführbarkeit oder Betriebsreife.

## Zeitfolge und Datenformat

Alle Zeitstempel sind nichtnegative, ganzzahlige UTC-Unix-Millisekunden.
Eingaben müssen strikt die Folge
`final_input_at < signal_at < received_at < book.timestamp` erfüllen. Eine
Orderbuchliste muss bereits zeitlich aufsteigend sein; gleiche oder
rückwärtslaufende Zeitstempel sind mehrdeutig und werden abgelehnt. Nach dem
Empfang wird das erste Buch mit beiden Seiten verwendet. Einseitige Bücher
davor gelten als unvollständig. Ungültige Level, gekreuzte Bücher oder
ungültige Zeitstempel führen zu `InvalidEvidence`; fehlt ein vollständiges
Buch nach Empfang oder reicht dessen Tiefe nicht für die gesamte Menge, gibt
es `Unscorable` statt einer Teilwertung.

Ein Buch hat ausschließlich diese Struktur:

```python
{
    "timestamp": 101,
    "bids": [[99, 1], [98, 2]],  # streng fallend nach Preis
    "asks": [[100, 1], [102, 2]],  # streng steigend nach Preis
}
```

Mengen werden der Reihe nach über Preisstufen gefüllt: Long-Einstieg kauft
Asks und Long-Ausstieg verkauft Bids; Short-Einstieg verkauft Bids und
Short-Ausstieg kauft Asks. Beide Orderlegs müssen vollständig gedeckt sein.
`evaluate_round_trip` erhält getrennte Entry- und Exit-Buchfolgen. Der
Exit-Empfang muss nach dem gewählten Entry-Buch liegen, und auch für den
Ausstieg wird das erste vollständige Buch nach Empfang ausgewählt.

Gebühren werden einmal pro Fill auf dessen Notional berechnet. Die angegebene
Fundingrate wird genau einmal auf das Entry-Notional angewandt: positive Rate
bedeutet Zahlung für Long und Gutschrift für Short. Es gibt keine implizite
Wiederholung, Hochrechnung oder weitere Kostenannahme.

## Ausführen

Nur Python-Standardbibliothek, keine Installation und kein Netzwerkzugriff:

```sh
python3 -m unittest discover -s research/achi-execution-3111 -p 'test_*.py'
```

Der Testbestand erzeugt alle Daten lokal und synthetisch. Der Rückgabewert
`RoundTrip` ist nur eine deterministische Rechenhilfe. Er belegt weder
Marktliquidität noch tatsächliche Ausführbarkeit, Strategiequalität,
operativen Status oder Handelsberechtigung.
