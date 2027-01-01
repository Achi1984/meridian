"""GB02. Only arithmetic, never exchange orders."""

from itertools import product
import json
from pathlib import Path


def paths():
    for sides in product((1, -1), repeat=14):
        directions = sides[:8] + (1,) + sides[8:] + (1, -1)
        balance = 150.40
        fees = 0.0
        trades = []
        for i, d in enumerate(directions, 1):
            move = -0.015 if i == 9 else 0.018
            nominal = balance * 20
            fee = 0.0004 * nominal * (2 + d * move)
            pnl = nominal * move - fee
            fees += fee
            balance += pnl
            trades.append([d, round(pnl, 2), round(balance, 2)])
        if [
            round(balance, 2),
            round(fees, 2),
            trades[8][1],
            trades[15][1],
            trades[16][1],
            trades[5][2],
        ] == [11654.38, 586.04, -505.67, 2218.54, 2983.90, 886.43]:
            yield dict(fees=round(fees, 2), direction_pnl_balance=trades)


if __name__ == "__main__":
    Path("claim_result.json").write_text(json.dumps(list(paths()), indent=2))
