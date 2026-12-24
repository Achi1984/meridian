"""Kontrollrechnung beidseitiger Nettostopp (M15.19, Refs #2474).

Stoppreis, bei dem der Nettoverlust 10 % des Einstiegsnominals erreicht,
inklusive Kosten und kumuliertem Funding. Nur Standardbibliothek.
"""

MAX_LOSS = 0.10


def threshold(entry, side, credit, bps):
    """Stoppreis für 10 % Nettoverlust.

    side: +1 Long, -1 Short.
    credit: empfangenes Funding als Anteil des Einstiegsnominals (negativ = Zahlung).
    bps: Kosten je Seite (Ein- und Ausstieg) auf das jeweilige Nominal.

    Mit x = Stopp/entry und c = bps/10000:
      Long : (x-1) + credit - c(1+x) = -0.1
      Short: (1-x) + credit - c(1+x) = -0.1
    Begrenzt auf höchstens 10 % Preisbewegung gegen die Position;
    Short-Schwelle mindestens 0.
    """
    if side not in (1, -1):
        raise ValueError("side muss +1 oder -1 sein")
    if entry <= 0:
        raise ValueError("entry muss positiv sein")
    c = bps / 10000.0
    if c < 0 or c >= 1:
        raise ValueError("bps außerhalb des gültigen Bereichs")
    if side == 1:
        x = (1 - MAX_LOSS - credit + c) / (1 - c)
        x = max(x, 1 - MAX_LOSS)
    else:
        x = (1 + MAX_LOSS + credit - c) / (1 + c)
        x = min(x, 1 + MAX_LOSS)
        x = max(x, 0.0)
    return entry * x
