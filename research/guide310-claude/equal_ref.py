"""Guide310 · Vergleich bei gleicher Nominalsumme (#3672).

Unabhängige Referenzfunktion, keine Abhängigkeit zu anderen Studien.
"""
import math


def scaled(legs, budget):
    """Gewinn in USDT, wenn alle Legs proportional auf ``budget`` skaliert werden.

    legs: Liste von (nominalgroesse > 0, einfache signierte Nettorendite).
    Gilt 0 <= budget <= Summe der Größen, wird jedes Leg mit budget/Summe
    multipliziert. Gewinn je Leg = Größe * Faktor * Rendite.
    Außerhalb dieses Bereichs oder bei ungültigen Eingaben: ValueError.
    """
    legs = list(legs)
    sizes, rets = [], []
    for leg in legs:
        size, ret = leg
        if not (math.isfinite(size) and size > 0):
            raise ValueError("Nominalgröße muss positiv und endlich sein")
        if not math.isfinite(ret):
            raise ValueError("Rendite muss endlich sein")
        sizes.append(float(size))
        rets.append(float(ret))
    total = math.fsum(sizes)
    if not (math.isfinite(budget) and 0 <= budget <= total):
        raise ValueError("budget muss zwischen 0 und der Summe der Größen liegen")
    if budget == 0:
        return 0.0
    factor = budget / total
    return math.fsum(s * factor * r for s, r in zip(sizes, rets))
