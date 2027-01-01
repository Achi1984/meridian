def factor(hot: bool, bear: bool, loss: bool) -> float:
    """Return the weekly target multiplier for three boolean signals."""
    if not all(type(value) is bool for value in (hot, bear, loss)):
        raise TypeError("hot, bear and loss must be booleans")
    if bear:
        return 0.0
    return (0.5 if hot else 1.0) * (0.5 if loss else 1.0)
