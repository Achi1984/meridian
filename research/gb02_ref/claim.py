"""GB02: Rechenprüfung einer synthetischen Gebührenbehauptung. Keine Marktaussage."""
import itertools

START = 11654.38 - 150.40
END, FEES, LOSS, T16 = 11654.38, 586.04, 505.67, 2218.54
LEV, TP, SL, FEE = 20, 0.018, 0.015, 0.0004
FIXED = {9: 1, 16: 1, 17: -1}  # +1 Long, -1 Short


def trade(capital, side, win):
    """Ein Trade mit Vollkapital; Gebühr je Seite auf tatsächlichen Nominalbetrag."""
    n = capital * LEV
    move = TP if win else -SL          # günstige Kursbewegung in Handelsrichtung
    exit_n = n * (1 + side * move)     # Long: Kurs +move, Short: Kurs -move
    fee = FEE * (n + exit_n)
    return n * move - fee, fee


def simulate(sides, compound=True):
    cap, fees, pnls = START, 0.0, []
    for i, s in enumerate(sides, 1):
        p, f = trade(cap if compound else START, s, i != 9)
        pnls.append(p); fees += f
        cap += p
    return cap, fees, pnls


def all_sides():
    for combo in itertools.product((1, -1), repeat=14):
        it = iter(combo)
        yield [FIXED[i] if i in FIXED else next(it) for i in range(1, 18)]


def matches(tol=0.02, compound=True):
    out = []
    for s in all_sides():
        cap, fees, p = simulate(s, compound)
        if abs(cap - END) <= tol and abs(fees - FEES) <= tol:
            out.append(s)
    return out


def lower_bound_net():
    """Untergrenze des Nettoergebnisses: alle Trades außer 9 gewinnen (Gewinn > 0)
    und Trade 16 allein bringt T16; der einzige Verlust ist LOSS."""
    return T16 - LOSS


if __name__ == "__main__":
    print("Treffer:", len(matches()), len(matches(compound=False)))
    print("Untergrenze Netto:", lower_bound_net(), "behauptet: 150.40")
