"""GB02: unabhängige Rekonstruktion einer Gebührenbehauptung (synthetisch, stdlib).

START = Anfangskapital, END = Endkapital. Je Trade 20x Vollkapital, 0,04 % je
Seite auf den tatsächlichen Nominalbetrag (Ein- und Ausstieg). Siege erreichen
TP 1,8 %, Trade 9 (Long) trifft SL 1,5 %. Keine Marktaussage.
"""
from decimal import Decimal as D, ROUND_HALF_UP
from itertools import product

START = D("150.40")
END = D("11654.38")
FEES = D("586.04")
LOSS9 = D("505.67")
WIN16 = D("2218.54")
N, LEV, FEE, TP, SL = 17, 20, D("0.0004"), D("0.018"), D("0.015")
LOSS_TRADE = 9
FIXED = {9: "L", 16: "L", 17: "S"}


def cent(x):
    return x.quantize(D("0.01"), ROUND_HALF_UP)


def simulate(dirs):
    """dirs: Zeichenfolge aus 'L'/'S' (Länge 17). Gibt (Endkapital, Gebühren, Netto je Trade)."""
    cap, fees, net = START, D(0), {}
    for i, d in enumerate(dirs, 1):
        notional = cap * LEV
        r = -SL if i == LOSS_TRADE else TP  # Ergebnis aus Sicht der Position
        sign = 1 if d == "L" else -1  # Preisbewegung: Long = r, Short = -r
        exit_notional = notional * (1 + r * sign)
        fee = (notional + exit_notional) * FEE
        pnl = notional * r - fee
        cap += pnl
        fees += fee
        net[i] = pnl
    return cap, fees, net


def matches():
    """Alle Richtungsfolgen, die Endkapital, Gebühren und Trade 9 auf den Cent treffen."""
    free = [i for i in range(1, N + 1) if i not in FIXED]
    found = []
    for combo in product("LS", repeat=len(free)):
        m = {**FIXED, **dict(zip(free, combo))}
        dirs = "".join(m[i] for i in range(1, N + 1))
        cap, fees, net = simulate(dirs)
        if (cent(cap), cent(fees), cent(-net[9]), cent(net[16])) == (END, FEES, LOSS9, WIN16):
            found.append(dirs)
    return found


if __name__ == "__main__":
    for d in matches():
        cap, fees, net = simulate(d)
        print(d, cent(cap), cent(fees), cent(net[9]), cent(net[16]))
