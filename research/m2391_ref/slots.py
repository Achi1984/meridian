"""Select concurrent entries without exceeding the slot or symbol limits."""

from heapq import heappop, heappush


def select(rows, limit):
    if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
        raise ValueError("limit must be a positive integer")
    if not isinstance(rows, list):
        raise ValueError("rows must be a list")

    previous_entry = 0
    for row in rows:
        if not isinstance(row, tuple) or len(row) != 3:
            raise ValueError("each row must be an (entry, exit, symbol) tuple")
        entry, exit_, symbol = row
        if (
            not isinstance(entry, int)
            or isinstance(entry, bool)
            or not isinstance(exit_, int)
            or isinstance(exit_, bool)
            or entry <= 0
            or entry >= exit_
            or entry < previous_entry
            or not isinstance(symbol, str)
            or not symbol
        ):
            raise ValueError("invalid or out-of-order row")
        previous_entry = entry

    active = []
    active_symbols = set()
    accepted = []
    for index, (entry, exit_, symbol) in enumerate(rows):
        while active and active[0][0] <= entry:
            _, expired_symbol = heappop(active)
            active_symbols.remove(expired_symbol)
        if len(active) < limit and symbol not in active_symbols:
            heappush(active, (exit_, symbol))
            active_symbols.add(symbol)
            accepted.append(index)
    return accepted
