def weights(q, model):
    if q not in (0.25, 0.5, 0.75):
        raise ValueError("q must be one of 0.25, 0.5, or 0.75")
    if model not in ("RE142", "RE143"):
        raise ValueError("model must be 'RE142' or 'RE143'")

    base_weight = q / 3
    reserve = 1 - q
    if model == "RE142":
        return base_weight, base_weight, base_weight, reserve, 0.0

    reserve_half = reserve / 2
    return base_weight, base_weight, base_weight + reserve_half, 0.0, reserve_half
