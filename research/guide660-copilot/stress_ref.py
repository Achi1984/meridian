"""Reference calculation for triple execution costs."""


def stress(side, entry, exit, funding, size, maker):
    quantity = size / entry
    gross = quantity * (side * (exit - entry) + funding)
    costs = quantity * ((5 if maker else 11) * entry + 11 * exit) * 3 / 10000
    return gross - costs
