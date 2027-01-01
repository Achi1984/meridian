"""Isolated liquidation-side reference signal."""


def signal(rows):
    totals = {"buy": 0, "sell": 0}
    seconds = {"buy": set(), "sell": set()}
    for second, side, nominal in rows:
        totals[side] += nominal
        seconds[side].add(second)

    if totals["buy"] == totals["sell"]:
        return 0

    side = "buy" if totals["buy"] > totals["sell"] else "sell"
    times = sorted(seconds[side])
    for index in range(len(times) - 2):
        if times[index + 2] - times[index] < 60:
            return -1 if side == "buy" else 1
    return 0
