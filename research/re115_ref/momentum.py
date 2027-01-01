def top(data):
    return sorted(
        data,
        key=lambda symbol: (-(data[symbol][-1] / data[symbol][0] - 1), symbol),
    )[:2]
